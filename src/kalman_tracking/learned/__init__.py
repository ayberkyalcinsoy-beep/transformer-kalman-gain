"""Learned-gain filters: the shared filter, its features, the gain networks and training."""

from kalman_tracking.learned.attention import AttentionRecorder
from kalman_tracking.learned.checkpoints import read_checkpoint, save_checkpoint
from kalman_tracking.learned.data import FilterData, FilterTensors, filter_data
from kalman_tracking.learned.estimator import LearnedGainEstimator
from kalman_tracking.learned.features import FeatureScales, KalmanNetFeatures
from kalman_tracking.learned.filter import FilterOutput, LearnedGainFilter, parameter_count
from kalman_tracking.learned.frame import shift_positions, track_origins
from kalman_tracking.learned.range_bearing import (
    RangeBearingFeatures,
    RangeBearingGainFilter,
    RangeBearingScales,
)
from kalman_tracking.learned.networks import (
    EncoderLayer,
    GainNetwork,
    GRUGainNetwork,
    TransformerGainNetwork,
    age_encoding,
    zero_last_layer,
)
from kalman_tracking.learned.training import (
    EpochRecord,
    LearningRateDecay,
    Stage,
    TrainingDiverged,
    TrainingResult,
    TrainingSettings,
    fit,
    squared_position_errors,
    validation_rmse,
)

__all__ = [
    "AttentionRecorder",
    "EncoderLayer",
    "EpochRecord",
    "FeatureScales",
    "FilterData",
    "FilterOutput",
    "FilterTensors",
    "GRUGainNetwork",
    "GainNetwork",
    "KalmanNetFeatures",
    "LearnedGainEstimator",
    "LearnedGainFilter",
    "LearningRateDecay",
    "RangeBearingFeatures",
    "RangeBearingGainFilter",
    "RangeBearingScales",
    "Stage",
    "TrainingDiverged",
    "TrainingResult",
    "TrainingSettings",
    "TransformerGainNetwork",
    "age_encoding",
    "filter_data",
    "fit",
    "parameter_count",
    "read_checkpoint",
    "save_checkpoint",
    "shift_positions",
    "squared_position_errors",
    "track_origins",
    "validation_rmse",
    "zero_last_layer",
]
