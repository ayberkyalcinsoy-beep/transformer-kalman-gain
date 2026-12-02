"""Layout of the target state vector.

The state is x = [px, py, vx, vy]: position in metres (east, north) and velocity in
metres per second, in a local Cartesian frame.
"""

STATE_DIM = 4
POSITION = slice(0, 2)
VELOCITY = slice(2, 4)
