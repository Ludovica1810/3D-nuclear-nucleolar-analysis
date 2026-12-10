### Overview
This pipeline performs semi-automatic 3D segmentation and quantification of nuclei and fibrillarin (FBL)-positive objects.

The workflow includes:

- automatic nuclear segmentation from the DAPI channel
- manual nuclear quality control in Napari
- automatic FBL segmentation inside corrected nuclei
- manual FBL quality control
- assignment of each FBL object to its parent nucleus
- generation of a final nucleus-level measurements table

The pipeline processes images one at a time and saves intermediate results after each completed image, allowing the analysis to be resumed without repeating previously processed images.


## Installation

Clone the repository:

```bash
git clone https://github.com/Ludovica1810/3D-nuclear-nucleolar-analysis.git
cd 3D-nuclear-nucleolar-analysis
```

Create the Conda environment using the provided `environment.yml` file:

```bash
conda env create -f environment.yml
```

Activate the environment:

```bash
conda activate nuclear_3d_if
```

All required Python dependencies and Napari plugins are installed through the environment file.

To check the installation:

```bash
python -m pip check
```

The pipeline can then be launched as described in the **How to run** section.


### How to run

Activate the Conda environment:

```bash
conda activate napari_env
```

Run the pipeline:

```bash
python main.py <input_folder> <output_folder>
```

For example:

```bash
python main.py /path/to/input_images /path/to/results
```

Where:

- `<input_folder>`: directory containing the original `.tif` images.
- `<output_folder>`: directory where the analysis results will be saved.

The script processes all `.tif` images located directly inside the input folder.



### Requirements

- The pipeline expects 3D multichannel TIFF images (.tif).

- The filename structure must be consistent because experimental metadata are extracted directly from the filename.

    Example:

    20260730_SH_CTRL.1_AHD_FIB_60Xoil_260810_fov001.tif

    The pipeline extracts metadata such as experiment date, sample type, treatment, technical replicate, markers, field of view, and original filename.

- Before running the pipeline, open config.py and check that the acquisition and segmentation settings match your images.

    Example channel configuration:

```python
CHANNEL_AXIS = 1
CHANNEL_NAMES = ["DAPI", "AHDC1", "FBL"]
DAPI_LAYER_NAME = "DAPI"
FBL_LAYER_NAME = "FBL"

# Acquisition parameters (µm)
Z_SPACING = 0.25
Y_SPACING = 0.29
X_SPACING = 0.29
``` 


**Important:**

- `DAPI_LAYER_NAME` and `FBL_LAYER_NAME` must exactly match their corresponding names in `CHANNEL_NAMES`.
- `NUCLEI_LABELS_NAME` and `FBL_LABELS_NAME` define the names of the segmentation layers in Napari and normally do not need to be changed.

Segmentation parameters can be adjusted in `config.py` to accommodate different images. Each parameter is documented in the configuration file, including its purpose and the expected effects of changing its value.

Parameter settings can be evaluated during the interactive segmentation workflow in Napari. We recommend testing them on a few representative images before processing the complete dataset.


### Interactive workflow in Napari


The pipeline includes manual quality-control steps in Napari.

- Nuclear QC

    After automatic DAPI segmentation:

    - manually inspect the nuclear labels and correct obvious segmentation errors when necessary
    - double-click a nucleus to mark it for exclusion or double-click it again to restore it
    - Napari tools also provide merge and split functions that can be used to correct a
      small number of incorrectly segmented nuclei: https://github.com/haesleinhuepf/napari-segment-blobs-and-things-with-membranes
    - press C when nuclear QC is complete

    After pressing C, the corrected nuclei are measured and FBL segmentation starts automatically.

  

- FBL QC

    After automatic FBL segmentation:
    - inspect the segmented FBL-positive objects
    - double-click an incorrect object to mark it for exclusion
    - double-click it again to restore it
    - press Q when FBL QC is complete

    After pressing Q, the corrected FBL labels and measurements are saved,
    FBL objects are assigned to their parent nuclei, and the final nucleus-level table for that image is generated.


When the image has been processed successfully, close the Napari window to continue to the next image.



### Output

Results are organized into two folders:

```text
output_folder/
├── channels_labels/
│   ├── *_DAPI.tif
│   ├── *_FBL.tif
│   ├── *_nuclei_labels.tif
│   └── *_nucleoli_labels.tif
│
└── tables/
    ├── *_nucleus_measurements.csv
    └── final_DATE_nucleus_measurements.csv
```

The channels_labels folder contains the saved image channels and corrected segmentation labels.

The tables folder contains one nucleus-level table for each completed image and one final table combining all processed images.
The final combined CSV contains one row per nucleus.
It includes:
- nuclear measurements
- number of segmented FBL-positive objects
- total and mean FBL volume
- total and mean FBL intensity
- derived measurements normalized to nuclear volume
- image metadata extracted from the filename



  
