"""ADS-B processing pipeline for the real-flight test (Phase 6).

Modules (imported one by one: `raw` must also load in the real-data environment, which has
no PyTorch or matplotlib):
    raw        the exported raw points of real flights (npz)
    cleaning   dropping missing, ground, repeated and same-time points; continuous stretches
    geodesy    latitude and longitude to local east-north metres (WGS 84)
    smoothing  interpolation to a 1 s grid and Savitzky-Golay smoothing; offsets from the path
    segments   fixed-length windows, turn rates, turns and legs
    pipeline   flights to labelled segments, speed classes, day split, track sets
"""
