# --------------------------------------------------------------------------------------------------
# -- Project : MLPro
# -- Package : mlpro.bf.plot
# -- Module  : _images.py
# --------------------------------------------------------------------------------------------------
# -- History :
# -- yyyy-mm-dd  Ver.      Auth.    Description
# -- 2026-12-09  1.0.0     DA       Render canvas image layers and 3D image planes
# --                                - Cache background visibility and renderer placement
# --------------------------------------------------------------------------------------------------

"""
Ver. 1.0.0 (2026-12-09)

Manage native Matplotlib canvas images and 3D plane surfaces.
"""


# 3rd party imports
import numpy as np
from matplotlib.image import BboxImage, imread
from matplotlib.transforms import Bbox



# Public API
__all__ = []



# --------------------------------------------------------------------------------------------------
def load_image(p_cache: dict, p_key: object, p_path: str) -> np.ndarray | None:
    """
    Return decoded RGBA pixels, retaining the current path's result.
    """

    # 1. Cache both successful and failed path lookups.
    if p_key not in p_cache or p_cache[p_key][0] != p_path:
        try:
            image = imread(p_path)
            if np.issubdtype(image.dtype, np.integer):
                image = image.astype(float) / np.iinfo(image.dtype).max
            if image.ndim == 2:
                image = np.repeat(image[..., None], 3, axis=2)
            if image.shape[2] == 3:
                image = np.concatenate((image, np.ones((*image.shape[:2], 1))), axis=2)
            if image.shape[2] != 4:
                image = None
        except (OSError, ValueError, SyntaxError):
            image = None
        p_cache[p_key] = p_path, image
    return p_cache[p_key][1]


# --------------------------------------------------------------------------------------------------
def canvas_bounds(
    p_figure, p_settings, p_layer: str, p_shape: tuple, p_magnification: float = 1
) -> Bbox:
    """
    Calculate the native image bounds in the active figure's display pixels.
    """

    # 1. Apply the fit or anchor relative to the active canvas.
    x0, y0, width, height = p_figure.bbox.bounds
    rows, cols = p_shape[:2]
    if p_layer == 'background':
        fit = p_settings.background_fit
        if fit == 'stretch':
            return p_figure.bbox
        scale = {
            'cover': max(width / cols, height / rows),
            'contain': min(width / cols, height / rows),
            'original': 1 / p_magnification,
        }[fit]
        w, h = cols * scale, rows * scale
        x, y = (width - w) / 2, (height - h) / 2
    else:
        w = width * p_settings.foreground_size
        h = w * rows / cols
        margin = width * p_settings.foreground_margin
        vertical, horizontal = p_settings.foreground_position.split('-')
        x = {'left': margin, 'center': (width - w) / 2, 'right': width - w - margin}[horizontal]
        y = {'bottom': margin, 'middle': (height - h) / 2, 'top': height - h - margin}[vertical]
    return Bbox.from_bounds(x0 + x, y0 + y, w, h)


# --------------------------------------------------------------------------------------------------
def _background_bounds(p_figure, p_settings: object):
    """
    Return a renderer callback that reuses the background's last placement.
    """

    # 1. Retain the last placement for consecutive renders with identical inputs.
    key = bounds = None

    def placement(p_renderer):
        nonlocal key, bounds
        shape = p_figure._mlpro_canvas_images[1]['background'].get_array().shape
        magnification = p_renderer.get_image_magnification()
        current = p_figure.bbox.bounds, magnification, shape, p_settings.background_fit
        if key != current:
            bounds = canvas_bounds(
                p_figure=p_figure, p_settings=p_settings, p_layer='background',
                p_shape=shape, p_magnification=magnification,
            )
            key = current
        return bounds

    return placement


# --------------------------------------------------------------------------------------------------
def sync_canvas(p_figure, p_settings, p_changed: str | None = None) -> None:
    """
    Reconcile a figure's two image layers and the covered patch state.
    """

    # 1. Avoid creating effect state until a canvas image is requested.
    state = getattr(p_figure, '_mlpro_canvas_images', None)
    if state is None:
        if p_settings is None or not (
            p_settings.background_image or p_settings.foreground_image
        ):
            return
        state = p_figure._mlpro_canvas_images = ({}, {}, {}, [None])
    cache, artists, patches, owner = state
    if owner[0] is not p_settings:
        cache.clear()
        p_figure._mlpro_background_visibility = (None, False)
        for artist in artists.values():
            artist.remove()
        artists.clear()
        owner[0] = p_settings

    # 2. Keep placement dynamic so a normal export uses its own pixel bounds.
    for layer, zorder in (('background', -100), ('foreground', 100)):
        path = getattr(p_settings, f'{layer}_image', None)
        if p_changed == f'{layer}_image' or (layer in cache and cache[layer][0] != path):
            cache.pop(layer, None)
            if layer == 'background':
                p_figure._mlpro_background_visibility = (None, False)
        opacity = getattr(p_settings, f'{layer}_alpha', 0)
        data = (
            load_image(p_cache=cache, p_key=layer, p_path=path)
            if path and opacity and getattr(p_settings, f'show_{layer}')
            else None
        )
        if layer == 'background' and data is not None:
            previous, contributes = p_figure._mlpro_background_visibility
            if previous is not data:
                contributes = bool(np.any(data[..., 3]))
                p_figure._mlpro_background_visibility = data, contributes
        else:
            contributes = data is not None and np.any(data[..., 3])
        if not contributes:
            if layer in artists:
                artists.pop(layer).remove()
            continue
        if layer not in artists:
            artist = BboxImage(
                bbox=(
                    _background_bounds(p_figure=p_figure, p_settings=p_settings)
                    if layer == 'background'
                    else lambda renderer: canvas_bounds(
                        p_figure=p_figure, p_settings=p_settings, p_layer='foreground',
                        p_shape=artists['foreground'].get_array().shape,
                        p_magnification=renderer.get_image_magnification(),
                    )
                ),
                zorder=zorder,
            )
            p_figure.add_artist(artist, clip=True)
            artists[layer] = artist
        artist = artists[layer]
        if layer == 'background':
            if getattr(artist, '_mlpro_source_image', None) is not data:
                artist.set_data(data)
                artist._mlpro_source_image = data
            if artist.get_alpha() != opacity:
                artist.set_alpha(opacity)
            if artist.get_interpolation() != p_settings.background_interpolation:
                artist.set_interpolation(p_settings.background_interpolation)
        else:
            artist.set_data(data)
            artist.set_alpha(opacity)
            artist.set_interpolation('bilinear')

    # 3. Restore the original fills on disable or when axes leave the figure.
    covered = set()
    if 'background' in artists:
        for axes in p_figure.axes:
            covered.add(axes.patch)
            if axes.name == '3d':
                covered.update(axis.pane for axis in (axes.xaxis, axes.yaxis, axes.zaxis))
    for patch in tuple(patches):
        if patch not in covered:
            patch.set_fill(patches.pop(patch))
    for patch in covered - patches.keys():
        patches[patch] = patch.get_fill()
        patch.set_fill(False)


# --------------------------------------------------------------------------------------------------
def sync_planes(p_axes, p_settings, p_retry: bool = False) -> None:
    """
    Reconcile six optional surfaces without updating the axes data limits.
    """

    # 1. Keep a bound owner's cache and surface records on the axes.
    state = getattr(p_axes, '_mlpro_image_planes', None)
    records = () if p_settings is None else p_settings.view_3d_image_planes
    if state is None and not any(record['enabled'] for record in records):
        return
    if state is None or state[0] is not p_settings:
        if state is not None:
            for _, artist in state[2].values():
                artist.remove()
        state = p_axes._mlpro_image_planes = (p_settings, {}, {})
    _, cache, surfaces = state
    if p_retry:
        cache.clear()
    if not records:
        return

    # 2. Rebuild only surfaces with changed pixels, options or data extents.
    limits = (p_axes.get_xlim3d(), p_axes.get_ylim3d(), p_axes.get_zlim3d())
    for slot, plane in enumerate(records):
        horizontal, vertical, normal = {
            'xy': (0, 1, 2), 'xz': (0, 2, 1), 'yz': (1, 2, 0)
        }[plane['orientation']]
        path = plane['image']
        if slot in cache and cache[slot][0] != path:
            cache.pop(slot)
        active = (
            plane['enabled'] and path and plane['alpha']
            and min(limits[normal]) <= plane['position'] <= max(limits[normal])
        )
        data = load_image(p_cache=cache, p_key=slot, p_path=path) if active else None
        key = (plane.copy(), limits, id(data))
        if slot in surfaces:
            if data is not None and surfaces[slot][0] == key:
                continue
            surfaces.pop(slot)[1].remove()
        if data is None:
            continue
        rows, cols = data.shape[:2]
        scale = plane['resolution'] / max(rows, cols)
        nr, nc = max(1, round(rows * scale)), max(1, round(cols * scale))
        row_indices = np.arange(nr) * rows // nr
        col_indices = np.arange(nc) * cols // nc
        rgba = data[row_indices[:, None], col_indices].copy()
        rgba[..., 3] *= plane['alpha']
        u, v = limits[horizontal], limits[vertical]
        if plane['fit'] == 'contain':
            ratio = min(abs(u[1] - u[0]) / cols, abs(v[1] - v[0]) / rows)
            u = np.mean(u) + np.sign(u[1] - u[0]) * np.array([-0.5, 0.5]) * cols * ratio
            v = np.mean(v) + np.sign(v[1] - v[0]) * np.array([-0.5, 0.5]) * rows * ratio
        grid = [None] * 3
        grid[horizontal], grid[vertical] = np.meshgrid(
            np.linspace(*u, nc + 1), np.linspace(*v[::-1], nr + 1)
        )
        grid[normal] = np.full((nr + 1, nc + 1), plane['position'])
        vertices = np.stack(grid, axis=-1)
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        quads = np.stack(
            (vertices[:-1, :-1], vertices[:-1, 1:], vertices[1:, 1:], vertices[1:, :-1]),
            axis=2,
        ).reshape(-1, 4, 3)
        artist = Poly3DCollection(quads, facecolors=rgba.reshape(-1, 4), shade=False)
        p_axes.add_collection3d(artist, autolim=False)
        surfaces[slot] = key, artist
