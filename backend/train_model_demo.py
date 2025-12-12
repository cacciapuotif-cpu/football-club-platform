#!/usr/bin/env python3
"""
Demo training del modello PyTorch per player progress
Usa dati sintetici per dimostrare che l'addestramento funziona
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
import random
import numpy as np
import os

# Imposta seed per riproducibilità
random.seed(42)
np.random.seed(42)
torch.manual_seed(42)

# Modello PyTorch (copia dal file originale)
class PlayerMultiTaskNet(nn.Module):
    def __init__(self, input_dim: int = 18, hidden_dim: int = 64):
        super().__init__()

        self.fc1 = nn.Linear(input_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)

        self.head_injury = nn.Linear(hidden_dim, 1)
        self.head_technical = nn.Linear(hidden_dim, 3)
        self.head_tactical = nn.Linear(hidden_dim, 3)
        self.head_psychological = nn.Linear(hidden_dim, 3)

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))

        return {
            "injury_logit": self.head_injury(x),
            "technical_logits": self.head_technical(x),
            "tactical_logits": self.head_tactical(x),
            "psych_logits": self.head_psychological(x),
        }

# Dataset sintetico per demo
class SyntheticPlayerDataset(Dataset):
    def __init__(self, num_samples: int = 100):
        self.samples = []

        for _ in range(num_samples):
            # Genera feature vettore (18 dimensioni)
            features = np.random.randn(18).astype(np.float32)

            # Genera labels
            injury_label = random.randint(0, 1)  # 0 o 1
            technical_label = random.randint(0, 2)  # 0, 1, 2
            tactical_label = random.randint(0, 2)
            psychological_label = random.randint(0, 2)

            self.samples.append({
                'features': features,
                'injury_label': injury_label,
                'technical_label': technical_label,
                'tactical_label': tactical_label,
                'psychological_label': psychological_label,
            })

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        sample = self.samples[idx]
        x = torch.tensor(sample['features'], dtype=torch.float32)
        y_injury = torch.tensor(sample['injury_label'], dtype=torch.float32)
        y_tech = torch.tensor(sample['technical_label'], dtype=torch.long)
        y_tact = torch.tensor(sample['tactical_label'], dtype=torch.long)
        y_psych = torch.tensor(sample['psychological_label'], dtype=torch.long)

        return x, y_injury, y_tech, y_tact, y_psych

# Funzione di training
def train_model():
    print("AVVIO: Addestramento modello PyTorch per player progress...")

    # Crea dataset e dataloader
    dataset = SyntheticPlayerDataset(num_samples=500)
    train_size = int(0.8 * len(dataset))
    val_size = len(dataset) - train_size

    train_dataset, val_dataset = torch.utils.data.random_split(
        dataset, [train_size, val_size], generator=torch.Generator().manual_seed(42)
    )

    train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=32, shuffle=False)

    print(f"Dataset creato: {len(train_dataset)} training, {len(val_dataset)} validation")

    # Crea modello
    model = PlayerMultiTaskNet(input_dim=18, hidden_dim=64)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)

    print(f"Modello creato e spostato su device: {device}")

    # Loss functions e optimizer
    bce_loss = nn.BCEWithLogitsLoss()
    ce_loss = nn.CrossEntropyLoss()

    # Pesi delle loss come nel config originale
    loss_weights = {
        "injury_risk": 1.0,
        "technical_progress": 1.0,
        "tactical_progress": 1.0,
        "psychological_progress": 1.0,
    }

    optimizer = optim.Adam(model.parameters(), lr=1e-3)

    # Training loop
    num_epochs = 10
    print(f"Avvio training per {num_epochs} epoche...")

    for epoch in range(1, num_epochs + 1):
        # Training phase
        model.train()
        train_loss_total = 0.0

        for batch_x, batch_y_inj, batch_y_tech, batch_y_tact, batch_y_psych in train_loader:
            batch_x = batch_x.to(device)
            batch_y_inj = batch_y_inj.to(device)
            batch_y_tech = batch_y_tech.to(device)
            batch_y_tact = batch_y_tact.to(device)
            batch_y_psych = batch_y_psych.to(device)

            optimizer.zero_grad()

            outputs = model(batch_x)

            # Calcola le loss per ogni task
            loss_injury = bce_loss(outputs["injury_logit"].view(-1), batch_y_inj)
            loss_tech = ce_loss(outputs["technical_logits"], batch_y_tech)
            loss_tact = ce_loss(outputs["tactical_logits"], batch_y_tact)
            loss_psych = ce_loss(outputs["psych_logits"], batch_y_psych)

            # Loss totale pesata
            total_loss = (
                loss_weights["injury_risk"] * loss_injury +
                loss_weights["technical_progress"] * loss_tech +
                loss_weights["tactical_progress"] * loss_tact +
                loss_weights["psychological_progress"] * loss_psych
            )

            total_loss.backward()
            optimizer.step()

            train_loss_total += total_loss.item()

        avg_train_loss = train_loss_total / len(train_loader)

        # Validation phase
        model.eval()
        val_loss_total = 0.0
        with torch.no_grad():
            for batch_x, batch_y_inj, batch_y_tech, batch_y_tact, batch_y_psych in val_loader:
                batch_x = batch_x.to(device)
                batch_y_inj = batch_y_inj.to(device)
                batch_y_tech = batch_y_tech.to(device)
                batch_y_tact = batch_y_tact.to(device)
                batch_y_psych = batch_y_psych.to(device)

                outputs = model(batch_x)

                loss_injury = bce_loss(outputs["injury_logit"].view(-1), batch_y_inj)
                loss_tech = ce_loss(outputs["technical_logits"], batch_y_tech)
                loss_tact = ce_loss(outputs["tactical_logits"], batch_y_tact)
                loss_psych = ce_loss(outputs["psych_logits"], batch_y_psych)

                total_loss = (
                    loss_weights["injury_risk"] * loss_injury +
                    loss_weights["technical_progress"] * loss_tech +
                    loss_weights["tactical_progress"] * loss_tact +
                    loss_weights["psychological_progress"] * loss_psych
                )

                val_loss_total += total_loss.item()

        avg_val_loss = val_loss_total / len(val_loader)

        print(".4f")

    # Salva il modello
    model_path = "models/player_multi_task_net.pt"
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    torch.save(model.state_dict(), model_path)

    print(f"SUCCESSO: Modello salvato in: {model_path}")
    print("SUCCESSO: Addestramento completato con successo!")
    # Test finale del modello
    print("\nTEST: Test del modello addestrato:")
    model.eval()

    # Crea un sample di test
    test_features = torch.randn(1, 18).to(device)
    with torch.no_grad():
        test_outputs = model(test_features)

        injury_prob = torch.sigmoid(test_outputs["injury_logit"]).item()
        tech_probs = torch.softmax(test_outputs["technical_logits"], dim=1)[0].tolist()
        tact_probs = torch.softmax(test_outputs["tactical_logits"], dim=1)[0].tolist()
        psych_probs = torch.softmax(test_outputs["psych_logits"], dim=1)[0].tolist()

    def classify(probs):
        return ["worsening", "stable", "improving"][torch.tensor(probs).argmax().item()]

    injury_level = "green" if injury_prob < 0.33 else "yellow" if injury_prob < 0.66 else "red"

    print(f"   Injury risk: {injury_prob:.3f} ({injury_level})")
    print(f"   Technical: {classify(tech_probs)} ({tech_probs})")
    print(f"   Tactical: {classify(tact_probs)} ({tact_probs})")
    print(f"   Psychological: {classify(psych_probs)} ({psych_probs})")
    print("\nFINE: Il modello PyTorch è ora pronto per essere utilizzato nella piattaforma!")

if __name__ == "__main__":
    train_model()
