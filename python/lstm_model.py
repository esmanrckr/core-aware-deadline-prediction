import torch.nn as nn


class DeadlineLSTM(nn.Module):
    def __init__(self, size, cfg):
        super().__init__()
        self.lstm = nn.LSTM(size, cfg["hidden"], cfg["layers"], batch_first=True,
                            dropout=cfg["dropout"] if cfg["layers"] > 1 else 0)
        self.head = nn.Linear(cfg["hidden"], 1)

    def forward(self, x):
        sequence, _ = self.lstm(x)
        return self.head(sequence[:, -1]).squeeze(-1)
