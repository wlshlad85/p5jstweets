import torch
import torch.nn as nn

class RegimeLSTM(nn.Module):
    """LSTM with attention for regime classification"""
    
    def __init__(self,
                 input_size: int = 20,
                 hidden_size_1: int = 128,
                 hidden_size_2: int = 64,
                 num_classes: int = 4,
                 dropout: float = 0.3):
        super().__init__()
        
        # Bidirectional LSTM layers
        self.lstm1 = nn.LSTM(input_size, hidden_size_1 // 2,
                             bidirectional=True, batch_first=True)
        self.dropout1 = nn.Dropout(dropout)
        
        self.lstm2 = nn.LSTM(hidden_size_1, hidden_size_2 // 2,
                             bidirectional=True, batch_first=True)
        self.dropout2 = nn.Dropout(dropout)
        
        # Attention mechanism
        self.attention = nn.Sequential(
            nn.Linear(hidden_size_2, hidden_size_2),
            nn.Tanh(),
            nn.Linear(hidden_size_2, 1)
        )
        
        # Classification head
        self.fc1 = nn.Linear(hidden_size_2, 128)
        self.relu = nn.ReLU()
        self.dropout3 = nn.Dropout(0.4)
        self.fc2 = nn.Linear(128, num_classes)
    
    def forward(self, x):
        """
        Args:
            x: (batch, seq_len, input_size)
        Returns:
            logits: (batch, num_classes)
        """
        # LSTM layers
        out, _ = self.lstm1(x)
        out = self.dropout1(out)
        out, _ = self.lstm2(out)  # (batch, seq_len, hidden_size_2)
        out = self.dropout2(out)
        
        # Attention
        attn_weights = self.attention(out)  # (batch, seq_len, 1)
        attn_weights = torch.softmax(attn_weights, dim=1)
        context = torch.sum(out * attn_weights, dim=1)  # (batch, hidden_size_2)
        
        # Classification
        out = self.fc1(context)
        out = self.relu(out)
        out = self.dropout3(out)
        logits = self.fc2(out)
        
        return logits
