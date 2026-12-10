=====================================================
Overview
=====================================================
This pipeline performs semi-automatic 3D segmentation and quantification of nuclei and fibrillarin (FBL)-positive objects.

The workflow includes:

- automatic nuclear segmentation from the DAPI channel
- manual nuclear quality control in Napari
- automatic FBL segmentation inside corrected nuclei
- manual FBL quality control
- assignment of each FBL object to its parent nucleus
- generation of a final nucleus-level measurements table

The pipeline processes images one at a time and saves intermediate results after each completed image, allowing the analysis to be resumed without repeating previously processed images.

=====================================================
Installation
=====================================================
Create a dedicated Conda environment with Napari and the packages required for the analysis:

```bash
conda create -n napari_env -c conda-forge python=3.10 napari=0.5.6 pyqt "numpy<2"
conda activate napari_env
````

Install the required Napari plugins:

```bash
python -m pip install \
  napari-tools-menu \
  napari-segment-blobs-and-things-with-membranes \
  napari-skimage-regionprops \
  napari-allencell-segmenter
```

Check that the installed packages are compatible:

```bash
python -m pip check
```

Launch Napari:

```bash
napari
```

=====================================================
How to run
=====================================================

Activate the conda environment 

conda activate napari_env

python main.py <input_folder> <output_folder> 

For example:

python main.py /path/to/input_images /path/to/results

<input_folder>: folder containing the original .tif images
<output_folder>: folder where the analysis results will be saved

The script processes all .tif images found directly inside the input folder.

=====================================================
Requirements
=====================================================

- The pipeline expects 3D multichannel TIFF images (.tif).

- The filename structure must be consistent because experimental metadata are extracted directly from the filename.

    Example:

    20260730_SH_CTRL.1_AHD_FIB_60Xoil_260810_fov001.tif

    The pipeline extracts metadata such as experiment date, sample type, treatment, technical replicate, markers, field of view, and original filename.

- Before running the pipeline, open config.py and check that the acquisition and segmentation settings match your images.

    Example channel configuration:

    CHANNEL_AXIS = 1
    CHANNEL_NAMES = ["DAPI", "FBL"] 
    DAPI_LAYER_NAME = "DAPI" 
    FBL_LAYER_NAME = "FBL"

    Aquisition parameters
    Z_SPACING = 0.25
    Y_SPACING = 0.29
    X_SPACING = 0.29


    Important:

    * `DAPI_LAYER_NAME` and `FBL_LAYER_NAME` must exactly match the  names in `CHANNEL_NAMES`.
    * `NUCLEI_LABELS_NAME` and `FBL_LABELS_NAME` are the names assigned to the segmentation layers in Napari and normally do not need to be changed.

    config.py allows the user to manually modify the segmentation parameters to make them better suited to different images.

    Detailed explanations of the effect of each segmentation parameter are provided directly in config.py.

    The effect of these changes can be checked during the interactive part of the pipeline,
    and the parameters can be tested on a few representative images before running the complete analysis.

=====================================================
Interactive workflow in Napari
=====================================================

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


=====================================================
Output
=====================================================

Results are organized into two folders:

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



  