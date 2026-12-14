===============================================================
Characterising the Gross Morphology of a Segmented Tissue Block
===============================================================

This example is found in the directory placenta-simulations/imageprocessing/morphology

Requirements
------------

.. code-block:: python

    import SimpleITK as sitk
    import networkx as nx
    import numpy as np
    from skan.csr import skeleton_to_csgraph
    from scipy.stats import variation
    import copy
    import skimage as sk
    import os
    import placentagen as pg
    from matplotlib import pyplot as plt

These are the packages you should have installed on your computer. For os and numpy, these often come with your python
install, but if not can be installed using pip. The package placentagen is developed in house, and details on how to
install can be found `at this link <https://github.com/VirturalPregnancy/placentagen.git>`_. Skan, scipy, and skimage
can be installed with pip. Matplotlib is used to plot a histogram of radii.

Running
-------

Once you are confident that you have all these packages installed, run the script. If you work in virtual environments, activate a virtual environment in which requirements are installed and execute
the following:

.. code-block:: console

    python gross_morphology.py


This executes the file that runs the example (gross-morphology.py).This will run the script with an example segmentation of a rodent placental vascular tree. 

Expected outputs
----------------

The results should write to a new directory (output/output.txt), where a number of parameters are written out. The parameters from the provided example data set are:

.. code-block:: text

	Foreground CCMP: 1
	Background CCMP: 1	
	Area: 1913224.9600000004
	Volume: 4771387.904000001
	Foreground volume fraction: 0.010822886252251349
	max radius: 23.75177688598633
	mean radius: 4.194707461208788
	median radius: 3.576589965820313
	min radius: 0.4
	Number of Terminal Branches: 414
	Number of Branch points: 414
	Number of Cycles: 1
	Fractal Dimension: 2.175285414826414
	Lacunarity: 59.80928723566969
 
The first two parameters  (**Villous CCMP**, **Intervillous CCMP**) deal with the number of distinctly connected components in the images. The connectivity we use
here is '6-connectivity', or 'face connectivity', where voxels of the same value are defined to be connected if they share a face.You can interpret the Foreground CCMP as the connected component representing 'foreground tissue' (pixel value > 0) and the Background CCMP as background label (pixel value = 0).

The next three parameters deal with gross geometric qualities of the foreground label, namely the segmented **volume**, the
segmented **surface area**, and the **volume fraction**. The surface area is calculated by adding up the sum of
segmented voxel faces exposed to the background space (exposed to voxels with a value of 0). The **volume fraction** is the
fraction of the image volume that is identified as foreground (typically tissue) - note if you are considering empty space (labelled 0) as a pore volume the porosity would be one minus this volume fraction.

Characteristics of the radius distribution of branches are then reported. All radii are derived from Euclidean distance maps of the skeletonised foreground structures. **max** (maximum), **mean**, **median**, and **min** (minimum) radii are reported. A simple illustration of the distribution of radii is also plotted on running this script which can be tailored to your own data.

The next three parameters look at characterising the branching properties of the villous skeleton. The skeleton is a
representation of the villous centreline, and represents the net connective information within the villous segmentation.
We consider the skeleton as a graph structure where voxels in the skeleton become nodes in the graph, with face - face
connections between voxels being represented as an edge between nodes. In this representation, branches are collections
nodes that form a vessel. In the graph representation, node degree is the number of edges that attach to a particular
node. Nodes of degree one are **terminal nodes**, and connect to only one other node. Nodes of degree two, connect to two
other nodes and are the main node type you get in branches. Higher degree nodes, have a degree of 3 or higher, and are
called **branch points**. Using the node degree definition, we can say that a branch is a collection of degree 2 nodes, that
connect either two branch nodes, or one branch node and one terminal node.

The **number of cycles** is the number of sets of branches in the graph representation of villous tissue connectivity that
form loops. These may be genuine loops or may be an indicator that you should check your segmentation for spurious branch connections.

The next two parameters look at characterising the relationship between scale and complexity using the **Fractal Dimension**, and the spatial heterogeneity, or patchiness, using **Lacunarity**.

Running on your own data
------------------------

Within the example script (gross-morphology.py), you simply need to point the code to your own segmentation and identify the pixel spacing in your segmentation

.. code-block:: python

    # FILE I/O parameters
    file_path = os.getcwd() + r'/input/F8-segment.nii.gz' #Path to input file
    spacing = [0.8,]*3 #The value in the square brackets is the pixel spacing (isotropic in this example)
