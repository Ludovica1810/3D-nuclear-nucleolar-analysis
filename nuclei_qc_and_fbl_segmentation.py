import config

from napari.utils.notifications import show_info
from nuclei_segmentation import measure_nuclei
from fbl_segmentation import segment_fbl, measure_fbl, qc_fbl


def qc_nuclei_and_segment_fbl(viewer, image_path, output_folder, metadata):
    
    """
    Run manual nuclei QC and then automatically segment fibrillarin.

    Workflow
    --------
   
    1. Correct nuclear labels manually.
    2. Press C.
    3. Measure and save corrected nuclei.
    4. Segment fibrillarin automatically.
    5. Activate manual fibrillarin QC.
    
    """

    print("Entered qc_nuclei_and_segment_fbl") 

    # Initialize an empty dictionary to store results 
    results = {
        "corrected_labels": None,
        "dapi_measures": None,
        "nuclei_output_path": None,
        "excluded_nuclei": None,
        "fbl_labels": None,
        "fbl_mask": None,
        "fbl_measures": None,
        "fbl_exclusion_state": None,
        "nuclei_completed": False
    }


    # Get the nuclei Labels layer
    nuclei_layer = viewer.layers[config.NUCLEI_LABELS_NAME]
    
    # Store the IDs of nuclei selected for removal
    excluded_nuclei = set() # Retrieve the nuclei Labels layer that was previously created by segment_nuclei().
    
    show_info(
        "Manually correct the nuclei labels. "
        "Double-click incorrect nuclei to exclude them. "
        "Double-click again to restore them. "
        "Press C when finished."
    )

    # ===================================================== 
    # DOUBLE-CLICK TO EXCLUDE / RESTORE A NUCLEUS 
    # =====================================================
    
    # Every time nuclei labels are double-clicked > run the function below 
    @nuclei_layer.mouse_double_click_callbacks.append
    def toggle_nucleus_exclusion(layer, event):

        clicked_label = layer.get_value(
            event.position,
            world=True
        )

        # Ignore clicks on the background
        if clicked_label is None or clicked_label == 0:
            return

        clicked_label = int(clicked_label)

        # Double-click again to undo the exclusion
        if clicked_label in excluded_nuclei:
            excluded_nuclei.remove(clicked_label)

            show_info(
                f"Nucleus {clicked_label} restored."
            )

        else:
            excluded_nuclei.add(clicked_label)

            show_info(
                f"Nucleus {clicked_label} marked for exclusion."
            )

        print(
            "Excluded nuclei:",
            sorted(excluded_nuclei)
        )

    # ===================================================== 
    # PRESS C TO CONFIRM THE NUCLEAR SEGMENTATION 
    # =====================================================
    
    @viewer.bind_key("c")
    def confirm_nuclei(viewer):
        if results["nuclei_completed"]:
            show_info("Nuclei have already been confirmed.")
            return

        # Remove excluded nuclei
        nuclei_labels = nuclei_layer.data.copy()

        for nucleus_label in excluded_nuclei:
            nuclei_labels[nuclei_labels == nucleus_label] = 0

        nuclei_layer.data = nuclei_labels # Update napari viewer to visualize correct labels StartStartStart
        nuclei_layer.refresh()


        # Store nuclei labels and nuclei measurment 
        corrected_labels, dapi_measures, nuclei_output_path = measure_nuclei(
            viewer=viewer,
            image_path = image_path, 
            labels_layer_name=config.NUCLEI_LABELS_NAME,
            output_folder=output_folder,
            z_spacing=config.Z_SPACING,
            y_spacing=config.Y_SPACING,
            x_spacing=config.X_SPACING
        )

        results["corrected_labels"] = corrected_labels
        results["dapi_measures"] = dapi_measures
        results["nuclei_output_path"] = nuclei_output_path
        results["excluded_nuclei"] = excluded_nuclei.copy()

        
        # Mark the nuclear QC step as completed 
        results["nuclei_completed"] = True

        show_info(
            f"Nuclei confirmed: {len(dapi_measures)} nuclei measured. "
            "Segmenting fibrillarin."
        )

        
        # =====================================================  
        # SEGMENT FIBRILLARIN 
        # ===================================================== 
        #
        # Segment fibrillarin and perform segmentation QC inside the 
        # confirmed nuclear regions running the functions within "fbl_segmentation.py"

        # Segmentation step 
        fbl_labels, fbl_mask = segment_fbl(
            viewer=viewer,
            corrected_labels=corrected_labels
        ) 

        
        # Measure segmented fibrillarin objects
        fbl_measures, fbl_widget = measure_fbl(
            viewer=viewer,
            fbl_labels=fbl_labels
        )

        results["fbl_labels"] = fbl_labels
        results["fbl_mask"] = fbl_mask
        results["fbl_measures"] = fbl_measures
        
        # Do the fibrillarin QC workflow. 
        # 
        # qc_fbl() returns a dictionary that keeps track of 
        # the final FBL QC state and, when QC is completed, 
        # contains the final nucleus-level results table.
        
        results["fbl_exclusion_state"] = qc_fbl(viewer = viewer,
                                                image_path = image_path,
                                                output_folder = output_folder, 
                                                fbl_measures = fbl_measures,
                                                table_widget = fbl_widget,
                                                corrected_labels= corrected_labels,
                                                dapi_measures= dapi_measures, 
                                                metadata = metadata
                                               )

    return results
