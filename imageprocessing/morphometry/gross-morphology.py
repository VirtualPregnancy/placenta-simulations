#%% Imports
import SimpleITK as sitk
import networkx as nx
import numpy as np
from skan.csr import skeleton_to_csgraph
from scipy.stats import variation
import copy
import skimage as sk
import os
import placentagen as pg
from pathlib import Path
from reproimage.image_operations import binary_fractal_window_series, surface_area, Lacunarity,efficient_largest_ccmp_filter
from reproimage.utils import cubify
from matplotlib import pyplot as plt

# FILE I/O parameters
#file_path = os.getcwd() + r'/input/F8-segment.nii.gz' #Path to input file
root = os.getcwd() 
file_path = Path(root).resolve().parents[0] / "sample-images" / "vessel_bifurcation_mask.nii.gz"#Path to input file
spacing = [0.8,]*3 #The value in the square brackets is the pixel spacing (isotropic in this example)


def junction_node_subgraph(graph):
    """
    :param graph:
    :return:
    """
    jgraph = copy.deepcopy(graph)
    # Iterate through the edges and remove attributes
    for u, v, attrs in jgraph.edges(data=True):
        for attr_key in list(attrs.keys()):
            jgraph[u][v].pop(attr_key)

    parallel_edges = True
    while parallel_edges:
        parallel_edges = False
        for node in graph.nodes():
            if jgraph.has_node(node):
                if graph.degree[node] == 2: # for degree 2 nodes

                    new_edge = []
                    # assert len(list(jgraph.neighbors((item[0])))) == 2
                    for n_node in jgraph.neighbors(node):
                        new_edge.append(n_node)
                    # print(f"Processing node: {node}, with neighbors: {new_edge}")
                    if len(new_edge) == 2:
                        new_path = []
                        for edge in jgraph.edges(node):
                            if jgraph.get_edge_data(edge[0], edge[1]) != {}:
                                # print(jgraph.get_edge_data(edge[0], edge[1]))
                                new_path = jgraph.get_edge_data(edge[0], edge[1])['path']
                        jgraph.remove_node(node)
                        u, v = new_edge
                        # print(f'adding edge: {u,v}')
                        if not jgraph.has_edge(u, v):
                            jgraph.add_edge(u, v)
                            if jgraph.get_edge_data(u, v) == {}:
                                new_path.append(node)
                                nx.set_edge_attributes(jgraph, {(u, v): new_path}, name='path')
                        else:
                            parallel_edges = True
                    elif len(new_edge) == 1:
                        for edge_node in [node, new_edge[0]]:
                            if graph.degree[edge_node] == 2:
                                jgraph.remove_node(edge_node)
                #else:
                    # print(f"not processing node: {node}, with degree: {jgraph.degree[node]}, and neighbors: {list(jgraph.neighbors(node))}")

    return jgraph

def get_node_degree_set(graph, degreeValue):
    deg = nx.degree(graph)
    degree_node_set = []
    for node in graph.nodes:
        if deg[node] == degreeValue:
            degree_node_set.append(node)
    return degree_node_set
# for sample, case, resolution in zip(samples, cases, resolutions):

def process_file(seg, spacing, export_directory, smoothing_radius = 2, smoothing = False, downsample_radius = None, ):

    print(f"Processing with smoothing: {smoothing}, downsampling: {downsample_radius!=None}, sample spacing: {spacing}")

    grid_spacings = [2,4,8,16,32]
    results = {}
    seg = sitk.Cast(seg, sitk.sitkUInt8)
    if downsample_radius:
        downsample_radius = int(downsample_radius)
        dss_filter = sitk.ResampleImageFilter()
        dss_filter.SetInterpolator(sitk.sitkNearestNeighbor)
        dss_filter.SetSize([int(x / downsample_radius) for x in seg.GetSize()])
        dss_filter.SetOutputSpacing(
            [x * downsample_radius for x in spacing])  # sct resolution hardcoded to be 0.8 microns isotropic

        dss_filter.SetOutputOrigin(seg.GetOrigin())
        seg = dss_filter.Execute(seg)
    else:
        seg.SetSpacing(spacing)


    if smoothing:
        closing_filter = sitk.BinaryMorphologicalClosingImageFilter()
        closing_filter.SetKernelType(sitk.sitkBall)
        closing_filter.SetKernelRadius((smoothing_radius,) * seg.GetDimension())

        opening_filter = sitk.BinaryMorphologicalOpeningImageFilter()
        opening_filter.SetKernelType(sitk.sitkBall)
        opening_filter.SetKernelRadius((smoothing_radius,) * seg.GetDimension())

        seg = closing_filter.Execute(seg)
        seg = opening_filter.Execute(seg)

    seg = sitk.BinaryFillhole(seg)
    seg = efficient_largest_ccmp_filter(seg)
    spacing = seg.GetSpacing()[0]

    ccmp_villae = sitk.ConnectedComponent(seg)
    ccmp_intervillae = sitk.ConnectedComponent(seg == 0)
    results["Foreground CCMP"] = sitk.GetArrayViewFromImage(ccmp_villae).max()
    results["background CCMP"] = sitk.GetArrayViewFromImage(ccmp_intervillae).max()

    results['Area'] = surface_area(seg)
    results['Volume'] = np.sum(sitk.GetArrayFromImage(seg).flatten()) * spacing ** 3
    results['Foreground volume fraction'] = results['Volume'] / (seg.GetNumberOfPixels() * spacing ** 3)

    seg_arr = sitk.GetArrayFromImage(seg > 0)
    skel = sk.morphology.skeletonize_3d(seg_arr)

    # %% convert Skeleton to graph
    

    print('Creating graph from skeleton')
    dimensions = 3
    pixel_graph, coordinates = skeleton_to_csgraph(skel)
    coordinates = np.array(coordinates).astype(int)
    if coordinates.shape[1] > 3:
        coordinates = coordinates.T
    elems,nodes, nodal_degrees = pg.create_graph_structure(pixel_graph, coordinates, 3,'arteries',f'{export_directory}/tree')
    print('Creating Euclidean signed distance imaging')
    distance = sitk.SignedMaurerDistanceMapImageFilter()
    distance.InsideIsPositiveOn()
    distance.SquaredDistanceOff()
    distance_img = distance.Execute(seg)
    print("Creating an initial Euclid distance based radius for each element in the graph")
    euclid_radii = pg.find_radius_euclidean(distance_img, elems,nodes)
    euclid_radii = euclid_radii[euclid_radii > 0]
    euclid_radii = euclid_radii*spacing
    results['max radius']=np.max(euclid_radii)
    results['mean radius']=np.mean(euclid_radii)
    results['median radius']=np.median(euclid_radii)
    results['min radius']=np.min(euclid_radii)
    
    # deleting the skeleton from memory, again in case we are dealing with large datasets that take up heaps of memory
    del skel

    nx_graph = nx.Graph(pixel_graph)

    # %% Terminal branch analysis
    degree_one_nodes = get_node_degree_set(nx_graph, 1)
    results['Number of Terminal Branches'] = len(degree_one_nodes)
    J_graph = junction_node_subgraph(nx_graph)
    results['Number of Branch points'] = J_graph.number_of_nodes() - results['Number of Terminal Branches']
    results['Number of Branch points'] = len(degree_one_nodes)
    results['Number of Cycles'] = len(nx.cycle_basis(J_graph))

    results["Fractal Dimension"] = binary_fractal_window_series(ccmp_villae, grid_spacings)

    # Lacunarity

    lacunarity_value = Lacunarity(ccmp_villae, grid_spacings)

    results["Lacunarity"] = sum(lacunarity_value)/len(grid_spacings)

    return results, euclid_radii

if __name__ == '__main__':

    
    export_directory = 'output'
    if not os.path.exists(export_directory):
        os.makedirs(export_directory)

    input_img = sitk.ReadImage(file_path)
    input_img = input_img > 0

    output, euclid_radii = process_file(input_img,spacing,export_directory)
    with open(os.getcwd() + f'/{export_directory}/output.txt', 'w') as f:
        for key in output.keys():
            f.write(f"{key}: {output[key]}\n")
            print(f"{key}: {output[key]}")
        print(f"Surface area to volume ratio: {output['Area']/output['Volume']}")
    print('Morphological processing complete')
    

    plt.rcParams.update({'font.size': 14}) # Sets a global default font size of 12

    plt.hist(euclid_radii)
    plt.xlabel('Radius')
    plt.ylabel('Count')
    plt.show()

