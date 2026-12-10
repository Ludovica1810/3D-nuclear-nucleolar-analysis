# =====================================================
# USER CONFIGURATION
# =====================================================
# Change these values only when acquisition settings change
# or after visually checking the segmentation in Napari.


# =====================================================
# IMAGE ACQUISITION SETTINGS
# =====================================================

# Position of the channel axis in the TIFF array.
# Example:
#   (Z, C, Y, X) -> CHANNEL_AXIS = 1
#   (C, Z, Y, X) -> CHANNEL_AXIS = 0
CHANNEL_AXIS = 1

# Channel names in the same order as stored in the TIFF.
CHANNEL_NAMES = ["DAPI", "AHDC1", "FBL"]

# Physical voxel size in micrometres.
# Update these values if pixel size or Z-step changes.
Z_SPACING = 0.25
Y_SPACING = 0.29
X_SPACING = 0.29


# =====================================================
# NUCLEAR SEGMENTATION
# =====================================================

# Must exactly match one name in CHANNEL_NAMES.
DAPI_LAYER_NAME = "DAPI"

# Name of the nuclear Labels layer in Napari.
NUCLEI_LABELS_NAME = "Nuclei"

# Radius of the 3D median filter, in voxels.
# Increase if DAPI is noisy; decrease if details are lost.
MEDIAN_RADIUS = 1

# Radius of binary closing, in voxels.
# Increase if nuclear masks contain small gaps.
# Too large values may connect neighbouring nuclei.
CLOSING_RADIUS = 1

# Minimum distance between watershed centers, in voxels.
# Increase if single nuclei are over-split.
# Decrease if touching nuclei remain merged.
WATERSHED_MIN_DISTANCE = 17

# Minimum accepted nuclear size, in voxels.
# Increase to remove more small debris.
MIN_OBJECT_SIZE = 800

# Width of the excluded image border, in voxels.
# Objects touching this border are removed.
# In 3D this also applies to the first and last Z-plane.
BORDER_BUFFER_SIZE = 1


# =====================================================
# FIBRILLARIN SEGMENTATION
# =====================================================

# Must exactly match one name in CHANNEL_NAMES.
FBL_LAYER_NAME = "FBL"

# Name of the final FBL Labels layer in Napari.
FBL_LABELS_NAME = "fbl_labels"

# Intensity normalization used only for segmentation.
# Change only after visually checking the FBL mask.
FBL_NORMALIZATION_RANGE = [1, 18]

# Gaussian smoothing applied before FBL thresholding.
# Order: (Z, Y, X).
# Increase if noisy; decrease if nearby objects merge.
FBL_GAUSSIAN_SIGMA = (0.5, 0.5, 0.5)

# Minimum accepted FBL-positive object size, in voxels.
# Increase to remove tiny false-positive objects.
FBL_MIN_OBJECT_SIZE = 18

# Connectivity used to define individual FBL objects in 3D.
# 1 = faces only
# 2 = faces + edges
# 3 = faces + edges + corners
# Higher values make object merging more permissive.
FBL_CONNECTIVITY = 2

