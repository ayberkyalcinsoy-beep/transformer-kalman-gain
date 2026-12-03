"""Maneuvering aircraft tracking with classical and learned Kalman filters.

Sub-packages:
    models         motion and measurement models
    simulation     trajectory generators, the simulated radar, reference integration
    datasets       synthetic track sets: simulation, phase labels, storage, quality checks
    filters        classical estimators (Kalman filter, IMM)
    learned        learned-gain filters (GRU, transformer)
    evaluation     error metrics and phase masks
    realdata       ADS-B processing pipeline
    experiments    building objects from configuration files, experiment runners
    visualization  figures
"""

__version__ = "0.1.0"
