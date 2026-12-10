# =====================================================
# LOAD LIBRARIES
# =====================================================

import numpy as np 
import pandas as pd 
import config 
from save_results import save_nucleoli_labels 
from relate_objects import relate_fbl_to_nuclei, summarize_per_nucleus 
from napari.utils.notifications import show_info 
from aicssegmentation.core.pre_processing_utils import intensity_normalization 
from scipy.ndimage import binary_closing, binary_fill_holes 
from skimage.filters import gaussian, threshold_otsu 
from skimage.measure import label, regionprops_table 
from skimage.morphology import ball, remove_small_objects 
from magicgui.widgets import Table


# =====================================================
# SEGMENT FBL-POSITIVE OBJECTS
# =====================================================

def segment_fbl(viewer, corrected_labels):
    """
    Segment FBL-positive objects inside the manually corrected nuclei.

    Main steps:
        1. retrieve the original FBL image
        2. restrict the image to nuclear regions
        3. normalize FBL intensity
        4. smooth the image with a Gaussian filter
        5. calculate an independent Otsu threshold for each nucleus
        6. create a binary FBL mask
        7. remove very small objects
        8. fill holes inside segmented objects
        9. restrict the final mask again to nuclear regions
       10. label individual FBL-positive objects
       11. display the final labels in Napari

    Parameters
    ----------
    viewer : napari.Viewer
        Napari viewer containing the original FBL image.

    corrected_labels : numpy.ndarray
        Final manually corrected nuclear label image.

    Returns
    -------
    fbl_labels : numpy.ndarray
        Label image where each segmented FBL-positive object
        has a unique integer label.

    fbl_mask : numpy.ndarray
        Binary mask containing all segmented FBL-positive voxels.
    """


    # =====================================================
    # GET THE ORIGINAL FBL IMAGE
    # =====================================================

    # Retrieve the original FBL intensity image from Napari.
    fbl = viewer.layers[config.FBL_LAYER_NAME].data


    # =====================================================
    # RESTRICT THE ANALYSIS TO NUCLEI
    # =====================================================

    # corrected_labels contains:
    #
    #   0       = background
    #   1,2,... = individual nuclei
    #
    # Therefore corrected_labels > 0 creates a binary mask
    # containing all accepted nuclei.
    nuclear_mask = corrected_labels > 0


    # Set all FBL voxels outside nuclei to zero.
    #
    # This ensures that FBL segmentation is performed
    # only within nuclear regions.
    fbl_nuclear = fbl.astype(np.float32) * nuclear_mask

    # Normalize the FBL intensity using the range defined
    # in config.py.
    #
    # This reduces the influence of extreme intensity values

    
    fbl_norm = intensity_normalization(
        fbl_nuclear,
        scaling_param=config.FBL_NORMALIZATION_RANGE
    )

    # Apply Gaussian smoothing to reduce noise
    # before thresholding.

    fbl_smooth = gaussian(
        fbl_norm,
        sigma=config.FBL_GAUSSIAN_SIGMA,
        preserve_range=True
    )


    # Initialize empty fibrillarin mask 
    fbl_mask = np.zeros_like(
        corrected_labels,
        dtype=bool
    )

    # Loop through all unique nuclear labels.
    #
    # Example:
    #   0 = background
    #   1 = nucleus 1
    #   2 = nucleus 2
    #   ...
    for nucleus_id in np.unique(corrected_labels):


        # Skip label 0 because it represents background.
        if nucleus_id == 0:
            continue

        # Create a binary mask containing only theREPORT
        # current nucleus.
        nucleus_mask = corrected_labels == nucleus_id


        # Extract the smoothed FBL intensities located
        # inside this nucleus.
        values = fbl_smooth[nucleus_mask]

        if values.size == 0 or np.all(values == values[0]):
            continue


        # Calculate an independent Otsu threshold
        # for this specific nucleus.
        threshold = threshold_otsu(values)


        # Mark voxels above the nucleus-specific threshold
        # as FBL-positive.
        fbl_mask[nucleus_mask] = (
            fbl_smooth[nucleus_mask] > threshold
        )
            

    # Remove connected components smaller than the minimum
    # size defined in config.py.
    #
    # These small objects are more likely to represent noise
    # or segmentation artefacts.
    
    fbl_mask = remove_small_objects(
        fbl_mask,
        min_size=config.FBL_MIN_OBJECT_SIZE
    )


    # Ensure that the final FBL mask remains restricted to nuclei
    fbl_mask = fbl_mask & nuclear_mask


    # Label each connected FBL object
    #   0 = background
    #   1 = FBL object 1
    #   2 = FBL object 2

    fbl_labels = label(
        fbl_mask,
        connectivity=config.FBL_CONNECTIVITY
    )


    # Display final segmented FBL objects.
    viewer.add_labels(
        fbl_labels,
        name=config.FBL_LABELS_NAME,
        scale=(
            config.Z_SPACING,
            config.Y_SPACING,
            config.X_SPACING
        )
    )


    return fbl_labels, fbl_mask



# =====================================================
# ADD A CUSTOM FBL MEASUREMENT
# =====================================================

def integrated_intensity(region_mask, intensity_image):
    """
    Calculate the total FBL fluorescence intensity
    inside one segmented FBL object.
    """

    # Select all intensity values belonging to the object
    # and sum them.
    return intensity_image[region_mask].sum()



# =====================================================
# MEASURE SEGMENTED FBL OBJECTS
# =====================================================

def measure_fbl(viewer, fbl_labels):
    """
    Measure all segmented FBL-positive objects.

    Each row of the resulting table corresponds to
    one segmented FBL object.

    Parameters
    ----------
    viewer : napari.Viewer
        Napari viewer containing the original FBL image.

    fbl_labels : numpy.ndarray
        Label image returned by segment_fbl().

    Returns
    -------
    fbl_measures : pandas.DataFrame
        Measurements for each segmented FBL object.

    table_widget : magicgui.widgets.Table
        Table displayed inside Napari.
    """


    # Retrieve the original FBL intensity image.
    #
    # Measurements such as mean and integrated intensity
    # are calculated from the original fluorescence image,
    # not from the normalized/smoothed image used for segmentation.
    
    fbl = viewer.layers[config.FBL_LAYER_NAME].data

    measures = regionprops_table(

        fbl_labels,
        intensity_image=fbl,
        spacing=(
            config.Z_SPACING,
            config.Y_SPACING,
            config.X_SPACING
        ),
        properties=(
            "label",
            "area",
            "centroid",
            "solidity",
            "extent",
            "intensity_mean",
            "intensity_max",
            "intensity_min"
        ),
        
        extra_properties=(integrated_intensity,)
    )


    # Convert the measurements into a pandas DataFrame.
    fbl_measures = pd.DataFrame(measures)
    fbl_measures = fbl_measures.rename(
        columns={
            "area": "volume_um3",
            "centroid-0": "z_centroid_um",
            "centroid-1": "y_centroid_um",
            "centroid-2": "x_centroid_um"
        }
    )

    # Show measurment in napari 
    table_widget = Table(
        value=fbl_measures.to_dict("list")
    )
    viewer.window.add_dock_widget(
        table_widget,
        name="FBL measurements"
    )
    viewer.layers[config.FBL_LABELS_NAME].features = fbl_measures


    return fbl_measures, table_widget



# =====================================================
# MANUAL FBL QUALITY CONTROL
# =====================================================

def qc_fbl(
    viewer,
    image_path,
    output_folder,
    corrected_labels,
    dapi_measures,
    fbl_measures,
    metadata,
    table_widget
):
    """
    Perform manual QC of segmented FBL objects.

    Workflow
    --------
    1. Double-click an incorrect FBL object to mark it for exclusion.
    2. Double-click it again to restore it.
    3. Press Q when QC is complete.
    4. Remove excluded FBL objects.
    5. Save the corrected FBL label image.
    6. Update the FBL measurements table.
    7. Assign each FBL object to its parent nucleus.
    8. Summarize FBL measurements per nucleus.
    9. Add image metadata to the final nucleus-level table.

    Returns
    -------
    exclusion_state : dict
        Dictionary containing the current and final FBL QC results.
    """


    fbl_layer = viewer.layers[config.FBL_LABELS_NAME] 

    # Initialize empty dictionary
    exclusion_state = {

        # IDs of FBL objects manually selected for removal.
        "excluded_labels": set(),

        # Final corrected FBL label image.
        "corrected_fbl_labels": None,

        # FBL measurements after removing excluded objects.
        "corrected_fbl_measures": None,

        # Path where corrected FBL labels are saved.
        "nucleoli_output_path": None,

        # Table linking each FBL object to a parent nucleus.
        "parent_child_df": None,

        # Mapping of nuclei to their corresponding FBL objects.
        "fbl_labels_by_parent": None,


        # Attach the same measurements to the FBL Labels layer
        # as Napari features.
        # Final nucleus-level summary table.
        "final_table": None,

        # Becomes True after the user presses Q.
        "completed": False
    }


    # Show QC instructions in Napari.
    show_info(
        "Double-click incorrect FBL objects to exclude them. "
        "Double-click again to undo. "
        "Press Q when finished."
    )


    # =====================================================
    # DOUBLE-CLICK TO EXCLUDE / RESTORE FBL OBJECTS
    # =====================================================

    @fbl_layer.mouse_double_click_callbacks.append
    def toggle_fbl_exclusion(layer, event):


        # Get the label under the mouse cursor.
        clicked_label = layer.get_value(
            event.position,
            world=True
        )


        # Ignore clicks on the background.
        if clicked_label is None or clicked_label == 0:
            return


        clicked_label = int(clicked_label)


        # If the object was already selected for exclusion,
        # remove it from the exclusion list.
        if clicked_label in exclusion_state["excluded_labels"]:

            exclusion_state["excluded_labels"].remove(
                clicked_label
            )

            show_info(
                f"FBL label {clicked_label} restored."
            )


        else:

            # Otherwise mark the object for exclusion.
            exclusion_state["excluded_labels"].add(
                clicked_label
            )

            show_info(
                f"FBL label {clicked_label} marked for exclusion."
            )


        # Print the current list of objects selected
        # for removal.
        print(
            "Excluded FBL labels:",
            sorted(exclusion_state["excluded_labels"])
        )


    # =====================================================
    # PRESS Q TO CONFIRM FBL SEGMENTATION
    # Once Q is pressed the function below will be executed
    # =====================================================

    @viewer.bind_key("q")
    def confirm_fbl_exclusion(viewer):


        # Prevent the QC confirmation from running twice.
        if exclusion_state["completed"]:
            show_info("FBL QC has already been completed.")
            return


        # Make a copy of the current FBL label image.
        corrected_fbl_labels = fbl_layer.data.copy()


        # Replace all voxels belonging to manually excluded
        # FBL objects with 0 (background).
        for label_id in exclusion_state["excluded_labels"]:

            corrected_fbl_labels[
                corrected_fbl_labels == label_id
            ] = 0


        # Update the FBL Labels layer in Napari.
        fbl_layer.data = corrected_fbl_labels
        fbl_layer.refresh()


        # =====================================================
        # SAVE CORRECTED FBL LABEL IMAGE
        # =====================================================

        nucleoli_output_path = save_nucleoli_labels(
            corrected_fbl_labels=corrected_fbl_labels,
            image_path=image_path,
            output_folder=output_folder
        )


        # =====================================================
        # REMOVE EXCLUDED OBJECTS FROM THE MEASUREMENT TABLE
        # =====================================================

        # Get the labels selected for removal.
        labels_to_remove = exclusion_state["excluded_labels"]


        # Keep only table rows corresponding to FBL labels
        # that were NOT excluded.
        rows_to_keep = ~fbl_measures["label"].isin(
            labels_to_remove
        )


        corrected_fbl_measures = (
            fbl_measures[rows_to_keep].copy()
        )


        # Update the Napari FBL layer features.
        fbl_layer.features = corrected_fbl_measures


        # Update the visible measurement table.
        table_widget.value = (
            corrected_fbl_measures.to_dict("list")
        )


        # =====================================================
        # ASSIGN EACH FBL OBJECT TO ITS PARENT NUCLEUS
        # details in relate "objects.py"
        # =====================================================

        # Determine which nucleus contains each corrected
        # FBL-positive object.
        #
        #
        # nucleus
        #   ├── FBL object 1
        #   ├── FBL object 2
        #   └── FBL object 3

        
        parent_child_df, fbl_labels_by_parent = relate_fbl_to_nuclei(
            viewer=viewer,
            corrected_labels=corrected_labels,
            corrected_fbl_labels=corrected_fbl_labels,
            dapi_measures=dapi_measures,
            corrected_fbl_measures=corrected_fbl_measures
        )

        # Convert the object-level FBL measurements into
        # one summary row per nucleus.
        #
        # For example, this may include:
        #   - number of FBL objects
        #   - total FBL volume
        #   - total FBL intensity
        #   - mean object volume
        #   - nuclear measurements
        
        final_table = summarize_per_nucleus(
            parent_child_df=parent_child_df,
            dapi_measures=dapi_measures
        )


        # =====================================================
        # ADD IMAGE METADATA
        # =====================================================

        # Add the same image-level metadata to every nucleus
        # belonging to this image. 
        #
        # Example:
        #   treatment
        #   technical replicate
        #   FOV
        #   filename
        
        for column_name, value in metadata.items():
            final_table[column_name] = value


        # =====================================================
        # STORE FINAL QC RESULTS
        # =====================================================

        exclusion_state["corrected_fbl_labels"] = corrected_fbl_labels
        exclusion_state["corrected_fbl_measures"] = corrected_fbl_measures
        exclusion_state["nucleoli_output_path"] = nucleoli_output_path
        exclusion_state["parent_child_df"] = parent_child_df
        exclusion_state["fbl_labels_by_parent"] = fbl_labels_by_parent
        exclusion_state["final_table"] = final_table

        # Mark FBL QC as completed.
        exclusion_state["completed"] = True


        # Number of manually excluded FBL objects.
        n_excluded = len(
            exclusion_state["excluded_labels"]
        )


        # =====================================================
        # PRINT COMPLETION MESSAGE 
        # =====================================================

        print(
            "Removed FBL labels:",
            sorted(exclusion_state["excluded_labels"])
        )

        print(
            f"Number of excluded FBL objects: {n_excluded}"
        )

        print(
            f"Total nuclei in table: {len(final_table)}"
        )


        completion_message = (
            "Image processed successfully. "
            "Close the Napari window to continue to the next image."
        )

        viewer.status = completion_message
        show_info(completion_message)


    # Return the shared QC dictionary.
    #
    # Like the nuclear QC dictionary, this object is updated
    # later when the user interacts with Napari and presses Q.
    
    return exclusion_state

