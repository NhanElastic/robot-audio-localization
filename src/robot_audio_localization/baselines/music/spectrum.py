import numpy as np


def music_frequency_spectrum(
    covariance: np.ndarray,
    steering_vectors: np.ndarray,
) -> np.ndarray:
    _, eigenvectors = np.linalg.eigh(covariance)
    noise_subspace = eigenvectors[:, :-1]
    projection = noise_subspace.conj().T @ steering_vectors
    denominator = np.sum(np.abs(projection) ** 2, axis=0)
    return 1.0 / np.maximum(denominator, np.finfo(float).tiny)
