Data management
===============

Data management in a framework is extremely important, which mostly refers to the organization, storage, and retrieval of data within the framework.
MLPro also provides such functionalities as saving data, loading data, storing data, creating a buffer, and plotting data.
This involves defining a data model that describes the structure and relationships between data elements, implementing mechanisms for storing and retrieving data, and managing data consistency and integrity.
A well-designed data management system is essential for the efficient and effective processing of data within the framework.

On this page, the data management within the MLPro framework is explained.
However, an explanation of the plotting functionality is provided in the :ref:`next subchapter <DataPlotting>` of this documentation.
The related data management classes can be accessed as follows:

.. code-block:: python

    from mlpro.bf.data import * 

Elementary data abstractions
----------------------------

MLPro provides abstractions for individual data points and data sets.
They can be imported directly:

.. code-block:: python

    from mlpro.bf.data import DataPoint, DataSet, DataSetNP

**DataPoint** represents a point in the feature space and optionally an associated point in
the label space. Both values can use arbitrary data representations. A data point does not
require a stream instance ID or timestamp.

**DataSet** holds an iterable of feature values and, optionally, an iterable of corresponding
label values. Both iterables must have the same cardinality and order if labels are supplied.
Iteration yields individual data points lazily without copying or materializing the entire
data set. Indexed access is available when the underlying containers support it.
Each data set also retains a mandatory feature set and an optional label set (instances of
``mlpro.bf.math.Set``) as dimension metadata, accessible as ``p_feature_set`` and ``p_label_set``.
The sets are retained by reference; callers ensure consistency with the data containers.

.. code-block:: python

    from mlpro.bf.math import Dimension, Set

    feature_set = Set()
    feature_set.add_dim(Dimension(p_name_short='x1'))
    feature_set.add_dim(Dimension(p_name_short='x2'))
    label_set = Set()
    label_set.add_dim(Dimension(p_name_short='y'))

    data = DataSet(
        p_feature_set=feature_set,
        p_feature_values=[[1.0, 2.0], [3.0, 4.0]],
        p_label_set=label_set,
        p_label_values=[0.0, 1.0]
    )

    for point in data:
        print(point.feature_values, point.label_values)

    first_point = data[0]

One-shot iterators are consumed during iteration. Mismatched feature and label cardinalities
raise a ValueError during iteration.

**DataSetNP** specializes DataSet for NumPy arrays. The first axis of each array indexes
individual data points. Optional labels must have the same first-axis length as the features.
The arrays may have different dtypes and trailing shapes and are retained without copying.
The inherited iteration and indexed access remain available, as does direct array access.

.. code-block:: python

    import numpy as np

    features = np.array([[1.0, 2.0], [3.0, 4.0]])
    labels = np.array([0, 1])
    data = DataSetNP(
        p_feature_set=feature_set,
        p_feature_values=features,
        p_label_set=label_set,
        p_label_values=labels
    )

    assert data.p_feature_set is feature_set
    assert data.p_label_set is label_set

    assert data.p_feature_values is features
    assert data.p_label_values is labels

Additional data management functionality
----------------------------------------

MLPro also provides the following data management functionality:

    1) **Data storing**
        The second possibility is to store a bunch of data in MLPro's **DataStoring** class with three different layers, as follows:

            - **Layer 1 - Data names** : the labels or the feature names of the data.

            - **Layer 2 - Frames** : the frames can be added to each label or feature name. If none, then the frame id can be set to '0' all the time.

            - **Layer 3 - Values** : the values can be added to each frame with a specific label or feature name.

        Therefore, to add value to the data storage, the users can use ``DataStoring.memorize(p_variable, p_frame_id, p_value)``, in which ``p_variable, p_frame_id, p_value`` refer to the feature name, the frame id, and the added value respectively.

        For better understanding : :ref:`Howto BF-003: Store and plot data <Howto BF 003>`
    
    2) **Buffering**
        The other data handling functionality is buffering by MLPro's **Buffer** class.
        The buffer is an important component in machine learning and online learning areas, where a number of data have to be stored, updated frequently, and also used for data sampling purposes.
        The following shows what the users can do with the buffer and how to define the buffer:

            - Redefining ``Buffer._gen_sample_ind(self, p_num: int)`` to set up a method of sampling data from the buffer or optionally simply using **BufferRnd** class with random sampling functionality.

            - Instantiating a buffer with a defined maximum buffer size.

            - Storing the target values with specific feature names using **BufferElement**.

            - Adding the buffer element to the buffer.

            - Optional functionalities:

                - Checking whether the buffer is full.

                - Obtaining all data from the buffer.

                - Sampling from the buffer.

                - Clearing the buffer. 
        
        For better understanding : :ref:`Howto BF-004: Buffers <Howto BF 004>`


    3) **Configuration data**
        A further class named **ConfigFile** enables persistent storage of program configuration data in a local JSON file.
        
    
**Cross reference**
    + :ref:`Howto BF-003: Store and plot data <Howto BF 003>`
    + :ref:`Howto BF-004: Buffers <Howto BF 004>`
    + :ref:`API Reference <target_api_bf_data>`
