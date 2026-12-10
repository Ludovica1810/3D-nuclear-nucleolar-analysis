# ===================================================== 
# LOAD LIBRARIES 
# =====================================================

from tifffile import imread
import napari
import config 

# ===================================================== 
# OPEN IMAGE IN NAPARI
# =====================================================

def open_image_in_napari(image):

    """ Read a TIFF image and open it in Napari. 
    
    The function: 
    1. reads the TIFF image from disk
    2. open a new Napari viewer 
    3. adds the image channels to the viewer 
    4. assigns channel names 
    5. sets the physical voxel size 
    
    Returns: 
    
    input_img : NumPy array containing the original image 
    viewer : Napari viewer containing the image channels 
    
    """
    
    input_img = imread(image)

    viewer = napari.Viewer()

    viewer.add_image(
        input_img,
        channel_axis = config.CHANNEL_AXIS,
        name = config.CHANNEL_NAMES,
        scale=(
            config.Z_SPACING,
            config.Y_SPACING,
            config.X_SPACING
        )
    )

    print("Layers:", viewer.layers)



    return input_img, viewer