def extract_metadata(image):
    """
    Extract experimental metadata from the image filename.

    Expected filename format:
        20260730_SH_CTRL.1_AHD_FIB_60Xoil_260810_fov001.tif
    """

    # Remove the extension and split the filename by "_"
    parts = image.stem.split("_")


    # =====================================================
    # CHECK FILENAME STRUCTURE
    # =====================================================

    # We expect at least 8 parts.
    if len(parts) < 8:
        raise ValueError(
            f"Unexpected filename format: {image.name}\n"
            f"Expected something like:\n"
            f"20260730_SH_CTRL.1_AHD_FIB_60Xoil_260810_fov001.tif"
        )


    # The treatment/technical replicate section should look
    # like "CTRL.1", "siA1.2", etc.
    if "." not in parts[2]:
        raise ValueError(
            f"Invalid treatment/technical replicate format "
            f"in filename: {image.name}\n"
            f"Expected format like CTRL.1 or siA1.2"
        )


    treatment, technical_replica = parts[2].split(".", maxsplit=1)


    # Check that the technical replicate can be converted
    # to an integer.
    if not technical_replica.isdigit():
        raise ValueError(
            f"Invalid technical replicate in filename: {image.name}\n"
            f"Found: {technical_replica}"
        )


    # The last part should look like "fov001".
    if not parts[-1].startswith("fov"):
        raise ValueError(
            f"Invalid FOV format in filename: {image.name}\n"
            f"Expected the filename to end with something like fov001"
        )


    fov_number = parts[-1].replace("fov", "", 1)

    # Check that the FOV number is actually numeric.
    if not fov_number.isdigit():
        raise ValueError(
            f"Invalid FOV number in filename: {image.name}\n"
            f"Found: {parts[-1]}"
        )


    # =====================================================
    # EXTRACT METADATA
    # =====================================================

    metadata = {
        "date": parts[0],
        "sample_type": parts[1],
        "markers": f"{parts[3]}-{parts[4]}",
        "treatment": treatment,
        "technical_replica": int(technical_replica),
        "fov": int(fov_number),
        "filename": image.name
    }

    return metadata
