"""Metrics on shared, visible facade samples."""

import cv2
import numpy as np


def masked_ssim(reference, predictions, visible):
    """Return luminance SSIM sums and a common, sufficiently observed window count."""
    weight = visible.astype(np.float64)

    def blur(values):
        return cv2.GaussianBlur(values, (11, 11), 1.5, borderType=cv2.BORDER_CONSTANT)

    mass = blur(weight)
    centers = visible & (mass >= 0.75)
    if not centers.any():
        return np.zeros(len(predictions)), 0
    mass = np.maximum(mass, 1e-8)

    def stats(image):
        gray = cv2.cvtColor(image.astype(np.float32), cv2.COLOR_RGB2GRAY).astype(np.float64)
        mean = blur(gray * weight) / mass
        variance = np.maximum(blur(gray**2 * weight) / mass - mean**2, 0)
        return gray, mean, variance

    source, source_mean, source_variance = stats(reference)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    sums = []
    for prediction in predictions:
        image, mean, variance = stats(prediction)
        covariance = blur(source * image * weight) / mass - source_mean * mean
        value = ((2 * source_mean * mean + c1) * (2 * covariance + c2)
                 / ((source_mean**2 + mean**2 + c1) * (source_variance + variance + c2)))
        sums.append(float(value[centers].clip(-1, 1).sum(dtype=np.float64)))
    return np.asarray(sums), int(centers.sum())
