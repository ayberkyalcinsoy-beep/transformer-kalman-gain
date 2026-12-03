"""How low a q the straight validation tracks want: RMSE after the burn-in of the Kalman
filter with several sigma_a, on the 109 validation tracks without turns (check 3's set)."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
from kalman_tracking.evaluation.metrics import rmse, squared_position_error
from kalman_tracking.experiments.config import load_yaml
from kalman_tracking.experiments.factory import build_trackers
from kalman_tracking.experiments.learning_checks import without_turns
from kalman_tracking.experiments.pipeline import Experiment
from kalman_tracking.experiments.training import load_training_data

config = load_yaml(root / "configs" / "train_gru.yaml")
experiment = Experiment.load(config, root)
data = load_training_data(experiment, config)
tracks = without_turns(data.validation)
scored = data.validation.times > data.burn_in_s
settings = experiment.settings
specs = {f"{s:g}": {"type": "kalman", "motion": {"type": "constant_velocity", "accel_std_mps2": s}}
         for s in (11.6, 0.5, 0.2, 0.1, 0.05, 0.02, 0.01, 0.001)}
trackers = build_trackers(specs, settings.filter_measurement_model, settings.initialization, data.dt_s)
print(len(tracks.measurements), "tracks")
for name, tracker in trackers.items():
    error = rmse(squared_position_error(tracker.track(tracks.measurements), tracks.states), scored)
    print(f"sigma_a {name:>6} m/s2: RMSE after the burn-in {error:6.1f} m")
