import numpy as np
import pandas as pd
import config

def relate_fbl_to_nuclei(
    viewer,
    corrected_labels,
    corrected_fbl_labels,
    dapi_measures,
    corrected_fbl_measures
):
    """
    Assign each corrected FBL object to its parent nucleus, create a
    parent-colored FBL layer in Napari and combine the measurements.
    """

    parent_child_results = []

    # Empty image that will store the parent nucleus label
    # at each FBL-positive voxel
    fbl_labels_by_parent = np.zeros_like(
        corrected_fbl_labels,
        dtype=corrected_labels.dtype
    )

    for fbl_label in corrected_fbl_measures["label"]:

        # Select voxels belonging to the current FBL object
        fbl_object = corrected_fbl_labels == fbl_label

        # Read nuclear labels underneath this FBL object
        overlapping_nuclei = corrected_labels[fbl_object]

        # Remove background
        overlapping_nuclei = overlapping_nuclei[
            overlapping_nuclei > 0
        ]

        # Skip objects not overlapping any nucleus
        if overlapping_nuclei.size == 0:
            continue

        # Count overlap with each nucleus
        nucleus_labels, voxel_counts = np.unique(
            overlapping_nuclei,
            return_counts=True
        )

        # Parent = nucleus with greatest voxel overlap
        assigned_nucleus = nucleus_labels[
            np.argmax(voxel_counts)
        ]

        parent_child_results.append({
            "nucleus_label": int(assigned_nucleus),
            "fbl_label": int(fbl_label)
        })

        # Give the FBL object the label of its parent nucleus
        fbl_labels_by_parent[fbl_object] = assigned_nucleus

    # Add the parent-assigned FBL objects to Napari
    viewer.add_labels(
        fbl_labels_by_parent,
        name="FBL by parent nucleus",
        scale=(
            config.Z_SPACING,
            config.Y_SPACING,
            config.X_SPACING
        )
    )

    parent_child_df = pd.DataFrame(parent_child_results)

    dapi_prefixed = dapi_measures.rename(
        columns={
            column: f"nuclear_{column}"
            for column in dapi_measures.columns
            if column != "label"
        }
    )

    fbl_prefixed = corrected_fbl_measures.rename(
        columns={
            column: f"fbl_{column}"
            for column in corrected_fbl_measures.columns
            if column != "label"
        }
    )

    parent_child_df = parent_child_df.merge(
        dapi_prefixed,
        left_on="nucleus_label",
        right_on="label",
        how="inner"
    ).drop(columns="label")

    parent_child_df = parent_child_df.merge(
        fbl_prefixed,
        left_on="fbl_label",
        right_on="label",
        how="inner"
    ).drop(columns="label")

    return parent_child_df, fbl_labels_by_parent



def summarize_per_nucleus(parent_child_df, dapi_measures):
    """
    Create one summary row for every nucleus, including nuclei with
    no detected FBL-positive objects.
    """

    # Summarize FBL measurements only for nuclei that contain FBL objects
    fbl_summary = (
        parent_child_df
        .groupby("nucleus_label")
        .agg(
            Nucleoli_Count=("fbl_label", "count"),
            Total_Fbl_Volume=("fbl_volume_um3", "sum"),
            Mean_Fbl_Volume_Per_Nucleolus=("fbl_volume_um3", "mean"),
            Total_Fbl_Intensity=("fbl_integrated_intensity", "sum"),
            Mean_Fbl_Intensity=("fbl_intensity_mean", "mean"),
            Mean_Fbl_Solidity=("fbl_solidity", "mean")
        )
        .reset_index()
    )

    # Start from every measured nucleus
    final_table = dapi_measures.rename(
        columns={
            "label": "nucleus_label",
            "volume_um3": "Nuclear_Volume"
        }
    ).copy()

    # Attach the nucleolar summary where available
    final_table = final_table.merge(
        fbl_summary,
        on="nucleus_label",
        how="left"
    )

    # Nuclei without detected nucleoli receive zero counts/totals
    zero_columns = [
        "Nucleoli_Count",
        "Total_Fbl_Volume",
        "Total_Fbl_Intensity"
    ]

    final_table[zero_columns] = (
        final_table[zero_columns].fillna(0)
    )

    # Count should be an integer
    final_table["Nucleoli_Count"] = (
        final_table["Nucleoli_Count"].astype(int)
    )

    # Mean values are undefined when no nucleoli are present.
    # Here we set them to zero for a complete numeric table.
    mean_columns = [
        "Mean_Fbl_Volume_Per_Nucleolus",
        "Mean_Fbl_Intensity"
    ]

    final_table[mean_columns] = (
        final_table[mean_columns].fillna(0)
    )

    # Derived measurements
    final_table["Nucleolar_Fraction_Of_Nucleus"] = (
        final_table["Total_Fbl_Volume"]
        / final_table["Nuclear_Volume"]
    )

    final_table["Nucleoli_Density"] = (
        final_table["Nucleoli_Count"]
        / final_table["Nuclear_Volume"]
    )

    final_table["Fbl_Intensity_Per_Nucleus_Volume"] = (
        final_table["Total_Fbl_Intensity"]
        / final_table["Nuclear_Volume"]
    )

    return final_table