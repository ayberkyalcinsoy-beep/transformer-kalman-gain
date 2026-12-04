"""Scratch: the same layer with torch's fused attention, to time it (not package code)."""
import runpy
import sys

import torch
import torch.nn.functional as F

from kalman_tracking.learned import networks


def forward(self, tokens, newest_only=False):
    batch, n, d_model = tokens.shape
    query, key, value = (
        self.query_key_value(self.attention_norm(tokens))
        .reshape(batch, n, 3, self.heads, d_model // self.heads)
        .permute(2, 0, 3, 1, 4)
    )
    if newest_only:
        tokens, query = tokens[:, -1:], query[:, :, -1:]
    mixed = F.scaled_dot_product_attention(query, key, value).transpose(1, 2).reshape(batch, -1, d_model)
    tokens = tokens + self.attention_output(mixed)
    return tokens + self.feedforward(self.feedforward_norm(tokens)), None


networks.EncoderLayer.forward = forward
sys.argv = [sys.argv[1], *sys.argv[2:]]
runpy.run_path(sys.argv[0], run_name="__main__")
