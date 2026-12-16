import SimpleITK as sitk
import os
from pathlib import Path
from reproimage.utils import confirm_directory
from reproimage.image_operations import filter_tongpob_greyscale,filter_tongpob_binary,largest_connected_component
"""
This script iterates over the uct_model_creation samples and applies the otsu threshold to each of the sample and then 
saves the segmentation in a nifty stack 
"""


verbose = True
root = os.getcwd() 
input_file_pth = Path(root).resolve().parents[1] / "sample-images" / "vessel_bifurcation_ct.nii.gz"
export_name = input_file_pth.name.removesuffix(".nii.gz")  # removes the file suffix leaving just the filename"vessel_bifurcation_ct"
    
export_directory = Path(root) / 'output'
if not input_file_pth.exists():
    print("Filepath does not exist, exiting:")
    print(input_file_pth)
    exit()

if not os.path.exists(export_directory):
    os.makedirs(export_directory)

input_file = str(input_file_pth)

export_file = export_directory / (export_name + '_seg.nii.gz')
output_file = str(export_file)
if verbose:
    print(f"Writing file to: {output_file}")
    

im = sitk.ReadImage(input_file)
im =filter_tongpob_greyscale(im,3,2)

otsu_filter = sitk.OtsuThresholdImageFilter()
otsu_filter.SetInsideValue(0)     # Pixels <= threshold gives you a dark background
otsu_filter.SetOutsideValue(1)    # Pixels > threshold for "yes" to foreground

im = otsu_filter.Execute(im)

im = filter_tongpob_binary(im,2)
im = sitk.Cast(im, sitk.sitkUInt8)#reducing filesize
sitk.WriteImage(im, output_file)
print(f"Thresholding complete")




