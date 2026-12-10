import pandas as pd
import numpy as np

import config
from save_results import save_nuclei_labels

from skimage.filters import threshold_otsu, median
from skimage.feature import peak_local_max
from skimage.measure import label, regionprops_table
from skimage.morphology import remove_small_objects, ball
from skimage.segmentation import clear_border, watershed
from scipy.ndimage import binary_fill_holes, binary_closing, distance_transform_edt
from magicgui.widgets import Table


# ===================================================== 
# NUCLEAR SEGMENTATION 
# =====================================================

def segment_nuclei(viewer):
    
    """
    
    Segment nuclei from the DAPI channel. 
    The segmentation parameters are defined in "config.py". 
    
    Main steps: 
    1. extract the DAPI image 
    2. smooth the image with a median filter (median filter smooth the signal preserving borders)
    3. apply thresholding 
    4. remove small objects
    5. separate touching nuclei 
    6. remove nuclei touching the image border 
    7. add the resulting labels to Napari 
    
    Returns 
    ------- 
    
    dapi_labels : numpy.ndarray 3D label image where: 
    0 = background 
    1, 2, 3, ... = individual nuclei 
    
    """   
    

    dapi = viewer.layers[config.DAPI_LAYER_NAME].data


    # Apply 3D median filter
    dapi_median = median(
        dapi,
        footprint=ball(config.MEDIAN_RADIUS)
    )

    
    # Apply Otsu thresholding 
    # Voxels birghter than threshold are part of nuclei
    dapi_binary = dapi_median > threshold_otsu(dapi_median)

    
    # Remove objects smaller than defined size 
    dapi_binary = remove_small_objects(
        dapi_binary,
        min_size=config.MIN_OBJECT_SIZE
    )


    # Remove holes inside enclosed objects 
    dapi_binary_close = binary_closing(
        dapi_binary,
        structure=ball(config.CLOSING_RADIUS)
    )

    dapi_binary_fill = binary_fill_holes(dapi_binary_close)

    # Distance of each nuclear voxel from the background
    distance = distance_transform_edt(
        dapi_binary_fill,
        sampling=(
            config.Z_SPACING,
            config.Y_SPACING,
            config.X_SPACING
        )
    )

    # Find local maxima
    # Each maximum is the candidate center of a nucleus 
    peak_coordinates = peak_local_max(
        distance,
        min_distance=config.WATERSHED_MIN_DISTANCE,
        labels=dapi_binary_fill,
        exclude_border=False
    )

    # Convert maxima coordinates into a marker image
    marker_mask = np.zeros_like(
        dapi_binary_fill,
        dtype=bool
    )

    marker_mask[tuple(peak_coordinates.T)] = True

    # Mark each candidate center with a label 
    markers = label(
        marker_mask,
        connectivity=1
    )
#AUTOMATIC NUCLEAR SEGMENTATION 
    # Split connected nuclei, starting from the candidate centers
    dapi_labels = watershed(
        -distance,
        markers=markers,
        mask=dapi_binary_fill
    )

    
    # Remove objects touching the borders (X, Y, Z)
    dapi_labels = clear_border(
        dapi_labels,
        buffer_size=config.BORDER_BUFFER_SIZE
    )

    
    # Show detected nuclei in Napari
    viewer.add_labels(
        dapi_labels,
        name=config.NUCLEI_LABELS_NAME,
        scale=(
            config.Z_SPACING,
            config.Y_SPACING,
            config.X_SPACING
        )
    )

    return dapi_labels

    
# ===================================================== 
# MEASURE NUCLEI 
# =====================================================
    
def measure_nuclei(viewer, image_path, labels_layer_name,
                             output_folder,
                             z_spacing, y_spacing, x_spacing):
    """
    
    Measure manually "corrected" nuclei and save the corrected label image.

    Returns
    -------
    corrected_labels : numpy.ndarray
        Corrected label image after removal of border-touching nuclei.

    dapi_measures : pandas.DataFrame
        Nuclear measurements, with physical dimensions calculated using
        voxel spacing.
        
    """

    # Get the manually corrected labels
    corrected_labels = viewer.layers[labels_layer_name].data.copy()

    # Update the same Napari label layer
    viewer.layers[labels_layer_name].data = corrected_labels
    viewer.layers[labels_layer_name].refresh()

    # Extract nuclear measurements
    measures = regionprops_table(
        corrected_labels,
        spacing=(z_spacing, y_spacing, x_spacing), # spacing needed for the conversion from voxels to um3
        properties=(
            "label",
            
            "area", # from documentation area (given as number of pixels in 2D, voxels in 3D) 
            # https://github.com/haesleinhuepf/napari-skimage-regionprops/blob/master/README.md
            
            "axis_major_length",
            "axis_minor_length",
            "solidity"
        )
    )

    dapi_measures = pd.DataFrame(measures)

    dapi_measures = dapi_measures.rename(
        columns={"area": "volume_um3"} # rename for clarity
    )

    # Show measurements in Napari
    table_widget = Table(value=dapi_measures.to_dict("list"))

    viewer.window.add_dock_widget(
        table_widget,
        name="Nuclear measurements"
    )

    viewer.layers[labels_layer_name].features = dapi_measures

    # Save corrected labels
    nuclei_output_path = save_nuclei_labels(
        
        corrected_nuclei_labels=corrected_labels,
        image_path=image_path,
        output_folder=output_folder
    
    )

    return corrected_labels, dapi_measures, nuclei_output_path


