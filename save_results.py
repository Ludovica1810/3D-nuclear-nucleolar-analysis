from pathlib import Path

import config
from tifffile import imwrite
import pandas as pd 


def create_output_folders(output_folder):
    """
    Create one shared output structure for all processed images.

    Returns
    -------
    channels_labels_folder : pathlib.Path
        Folder containing image channels and label images.

    tables_folder : pathlib.Path
        Folder containing measurement tables.
    """

    output_folder = Path(output_folder)

    channels_labels_folder = output_folder / "channels_labels"
    tables_folder = output_folder / "tables"

    channels_labels_folder.mkdir(parents=True, exist_ok=True)
    tables_folder.mkdir(parents=True, exist_ok=True)

    return channels_labels_folder, tables_folder


def save_channels(viewer, image_path, output_folder):
    """
    Save the original DAPI and FBL channels as separate 3D TIFF files.
    """

    image_path = Path(image_path)

    channels_labels_folder, _ = create_output_folders(output_folder)

    dapi_output_path = (
        channels_labels_folder /
        f"{image_path.stem}_DAPI.tif"
    )

    fbl_output_path = (
        channels_labels_folder /
        f"{image_path.stem}_FBL.tif"
    )

    imwrite(
        dapi_output_path,
        viewer.layers[config.DAPI_LAYER_NAME].data
    )

    imwrite(
        fbl_output_path,
        viewer.layers[config.FBL_LAYER_NAME].data
    )

    return dapi_output_path, fbl_output_path


def save_nuclei_labels(
    corrected_nuclei_labels,
    image_path,
    output_folder
):
    """
    Save manually corrected nuclear labels as a 3D TIFF file.
    """

    image_path = Path(image_path)

    channels_labels_folder, _ = create_output_folders(output_folder)

    nuclei_output_path = (
        channels_labels_folder /
        f"{image_path.stem}_nuclei_labels.tif"
    )

    imwrite(
        nuclei_output_path,
        corrected_nuclei_labels.astype("uint16")
    )

    return nuclei_output_path


def save_nucleoli_labels(
    corrected_fbl_labels,
    image_path,
    output_folder
):
    """
    Save manually corrected fibrillarin/nucleoli labels as a 3D TIFF file.
    """

    image_path = Path(image_path)

    channels_labels_folder, _ = create_output_folders(output_folder)

    nucleoli_output_path = (
        channels_labels_folder /
        f"{image_path.stem}_nucleoli_labels.tif"
    )

    imwrite(
        nucleoli_output_path,
        corrected_fbl_labels.astype("uint16")
    )

    return nucleoli_output_path



def save_final_table(output_folder, experiment_date):
    """
    Merge all saved per-image nucleus tables into one final CSV.
    """

    _, tables_folder = create_output_folders(output_folder)

    image_table_paths = sorted(
        tables_folder.glob("*_nucleus_measurements.csv")
    )

    # Exclude the already combined table if the script is restarted
    image_table_paths = [
        path
        for path in image_table_paths
        if not path.name.startswith("final_")
    ]

    if not image_table_paths:
        raise ValueError(
            "No per-image nucleus measurement tables were found."
        )

    all_image_tables = [
        pd.read_csv(path)
        for path in image_table_paths
    ]

    final_table = pd.concat(
        all_image_tables,
        ignore_index=True
    )

    final_table_path = (
        tables_folder
        / f"final_{experiment_date}_nucleus_measurements.csv"
    )

    final_table.to_csv(
        final_table_path,
        index=False
    )

    return final_table, final_table_path

def get_image_table_path(image_path, output_folder):
    
    """
    Return the expected CSV path for one processed image.

    This function does not save anything. It is also used by main.py
    to check whether an image has already been processed.
    """

    image_path = Path(image_path)

    _, tables_folder = create_output_folders(output_folder)

    image_table_path = (
        tables_folder
        / f"{image_path.stem}_nucleus_measurements.csv"
    )

    return image_table_path


def save_image_table(final_table, image_path, output_folder):
    
    """
    Save the final nucleus-level table for one image.

    One CSV is written immediately after that image is completed.
    """

    image_table_path = get_image_table_path(
        image_path=image_path,
        output_folder=output_folder
    )

    final_table.to_csv(
        image_table_path,
        index=False
    )

    return image_table_path