# =====================================================
# LOAD LIBRARIES 
# =====================================================

import sys
from pathlib import Path
import napari

# customized functions 
from metadata_extraction import extract_metadata
from open_img import open_image_in_napari
from nuclei_segmentation import segment_nuclei
from nuclei_qc_and_fbl_segmentation import qc_nuclei_and_segment_fbl
from save_results import get_image_table_path, save_channels, save_final_table, save_image_table

# =====================================================
# MAIN ANALYSIS FUNCTION 
# =====================================================

def main(input_folder, output_folder):
    input_folder = Path(input_folder)   # folder containing images in ".tiff" format 
    output_folder = Path(output_folder) # folder to save detected objects (e.g nuclei and nucleoli) and dataframe 

    image_paths = sorted(input_folder.glob("*.tif"))

    if not image_paths:
        raise FileNotFoundError(
            f"No TIFF images found in: {input_folder}"
        )

    # Use the metadata of the first image to name the final table
    
    first_metadata = extract_metadata(image_paths[0])
    experiment_date = first_metadata["date"] # store date of experiment 

    print(f"Found {len(image_paths)} images.")

    for index, image_path in enumerate(image_paths, start=1):

        # for each image found, extract metadata (date, sample, markers, treatment, replica) 
        metadata = extract_metadata(image_path)

        print(
            f"\nProcessing image {index}/{len(image_paths)}: "
            f"{image_path.name}"
        )
        print(metadata)

        # ===================================================== 
        # CHECK IF THIS IMAGE WAS ALREADY PROCESSED 
        # ===================================================== 
        # Determine the path where the per-image CSV table should be located. 
        # if the CSV already exists, 
        # we assume this image was successfully processed in an earlier run.
        # This is particularly useful if: 
        # - the script crashes halfway through 
        # - you stop the analysis manually 
        # - you restart the script later 
        # ======================================================
        
        image_table_path = get_image_table_path(
            image_path=image_path,
            output_folder=output_folder
        )

        if image_table_path.exists():
            print(
                f"Skipping already processed image: "
                f"{image_path.name}"
            )
            continue

        # ===================================================== 
        # OPEN IMAGE IN NAPARI 
        # Go to "open_img.py" for details
        # =====================================================
        
        _, viewer = open_image_in_napari(image_path)

        # ===================================================== 
        # SAVE ORIGINAL CHANNELS 
        # Go to "save_results.py" for details
        # =====================================================
        
        save_channels(viewer, image_path, output_folder)

        # ===================================================== 
        # RUN NUCLEAR SEGMENTATION FUNCTION
        # Go to nuclei_segmentation.py for details 
        # =====================================================

        print(f"Segmenting nuclei: {image_path.name}")
        
        segment_nuclei(viewer) 


        # Start the interactive analysis workflow. 
        # 
        # This function perform : 
        # 
        # 1. nuclear segmentation QC 
        # 2. manual correction if necessary 
        # 3. FBL segmentation # 4. FBL segmentation QC 
        # 5. exclusion of inappropriate nuclei 
        # 6. measurements 
        # 
        # The function returns a dictionary called analysis_results.
        # Go to "nuclei_qc_and_fbl_segmentation.py" for details
        
        analysis_results = qc_nuclei_and_segment_fbl(
            viewer, image_path, output_folder, metadata
        )


        # ===================================================== 
        # START NAPARI
        # =====================================================
        # The Python script waits here while you interact 
        # with the current image.
        
        napari.run()  # Once you close the Napari window, execution continues 
                      # from the line below.

        
        # qc_nuclei_and_segment_fbl() returns a dictionary called
        # analysis_results containing information from different 
        # steps of the analysis.
        
        fbl_qc_results = analysis_results["fbl_exclusion_state"] # Here we extract only the part related to the FINAL FBL QC step.

        # fbl_qc_results is therefore another dictionary containing,
        # "completed" -> tells us whether the FBL QC workflow 
        # was successfully completed 
        # 
        # "final_table" -> contains the final measurements table 
        # for this image after QC/exclusions 
        # 
        # We use these values below to decide whether the results 
        # for this image can be safely saved.
        
        if (
            fbl_qc_results is not None
            and fbl_qc_results["completed"]
            and fbl_qc_results["final_table"] is not None
        ):
            image_table_path = save_image_table(
                final_table=fbl_qc_results["final_table"],
                image_path=image_path,
                output_folder=output_folder
            )

            print(
                f"Saved image table: {image_table_path}"
            )

        else:
            print(
                f"WARNING: image was closed before processing "
                f"was completed: {image_path.name}"
            )

        print(f"Closed image: {image_path.name}")

    # ===================================================== 
    # BUILD FINAL COMBINED TABLE 
    # ===================================================== 
    # Once the loop has finished, all available per-image CSV 
    # files are combined into one final table. 
    # 
    # It creates the table from all image-level CSV files 
    # present in the output folder.
    
    final_table, final_table_path = save_final_table(
        output_folder=output_folder,
        experiment_date=experiment_date
    )

    print(
        f"\nFinal combined table saved to: "
        f"{final_table_path}"
    )

    print(
        f"Total nuclei in final table: "
        f"{len(final_table)}"
    )

    print("\nAll available images have been processed.")

# ===================================================== 
# RUN THE SCRIPT FROM THE TERMINAL 
# ===================================================== 
# This block runs only when this file is executed directly: 
# 
# python main.py ...

if __name__ == "__main__":
    if len(sys.argv) != 3:  # sys.argv contains all arguments written in the terminal

        # If the user did not provide both required arguments
        # print the correct command syntax and stop the program.
        
        print("Usage:")
        print("python main.py <input_folder> <output_folder>")
        sys.exit(1)

    main(
        input_folder=sys.argv[1],
        output_folder=sys.argv[2]
    )
