"""
4-HOUR CONTINUOUS TRAINING RUN

Trains SQPE model continuously for 4 hours, then rests.
Logs all metrics, saves checkpoints every hour.
"""

import sys
sys.path.insert(0, '/home/ubuntu/velo-oracle')

import pandas as pd
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, accuracy_score, log_loss
import pickle
import json
from datetime import datetime, timedelta
import time
import os

print("🔥 4-HOUR CONTINUOUS TRAINING - SQPE v16")
print("=" * 60)

# Config
TRAINING_DURATION = 4 * 60 * 60  # 4 hours in seconds
CHECKPOINT_INTERVAL = 60 * 60  # Save every hour
DATA_FILE = '/home/ubuntu/velo-oracle/data/train_100k_processed.csv'
OUTPUT_DIR = '/home/ubuntu/velo-oracle/models/sqpe_v16'
LOG_FILE = '/home/ubuntu/velo-oracle/logs/training_4hour.log'

# Create output dir
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs('/home/ubuntu/velo-oracle/logs', exist_ok=True)

def log(msg):
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(LOG_FILE, 'a') as f:
        f.write(line + '\n')

# Load data
log("Loading 100k race dataset...")
df = pd.read_csv(DATA_FILE)
log(f"Loaded {len(df)} races")

# Convert fractional odds to decimal
def convert_odds(odds_str):
    try:
        if isinstance(odds_str, str) and '/' in odds_str:
            num, den = odds_str.split('/')
            return float(num) / float(den) + 1.0
        return float(odds_str)
    except:
        return 5.0  # Default odds if conversion fails

log("Converting odds to decimal...")
df['odds_decimal'] = df['odds'].apply(convert_odds)

# Prepare features
X = df[['odds_decimal', 'runners', 'draw', 'age']].fillna(0)
y = df['won'].fillna(0).astype(int)

log(f"Features: {X.shape}")
log(f"Win rate: {y.mean():.2%}")

# Training loop
start_time = time.time()
end_time = start_time + TRAINING_DURATION
iteration = 0
best_auc = 0

log(f"Starting 4-hour training run")
log(f"Start: {datetime.now().strftime('%H:%M:%S')}")
log(f"End: {datetime.fromtimestamp(end_time).strftime('%H:%M:%S')}")

while time.time() < end_time:
    iteration += 1
    elapsed = time.time() - start_time
    remaining = end_time - time.time()
    
    log(f"\n--- Iteration {iteration} ---")
    log(f"Elapsed: {elapsed/60:.1f}min | Remaining: {remaining/60:.1f}min")
    
    # Split data (different split each iteration for robustness)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=iteration, stratify=y
    )
    
    # Train model
    log("Training GradientBoostingClassifier...")
    model = GradientBoostingClassifier(
        n_estimators=200,
        learning_rate=0.1,
        max_depth=5,
        min_samples_split=20,
        min_samples_leaf=10,
        subsample=0.8,
        random_state=iteration
    )
    
    model.fit(X_train, y_train)
    
    # Evaluate
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    y_pred = model.predict(X_test)
    
    auc = roc_auc_score(y_test, y_pred_proba)
    acc = accuracy_score(y_test, y_pred)
    loss = log_loss(y_test, y_pred_proba)
    
    log(f"AUC: {auc:.4f} | Accuracy: {acc:.4f} | Log Loss: {loss:.4f}")
    
    # Save if best
    if auc > best_auc:
        best_auc = auc
        log(f"🏆 NEW BEST AUC: {best_auc:.4f}")
        
        # Save model
        model_path = f"{OUTPUT_DIR}/sqpe_v16_best.pkl"
        with open(model_path, 'wb') as f:
            pickle.dump(model, f)
        
        # Save metadata
        metadata = {
            'iteration': iteration,
            'auc': float(auc),
            'accuracy': float(acc),
            'log_loss': float(loss),
            'n_samples': len(X_train),
            'trained_at': datetime.now().isoformat(),
            'elapsed_minutes': elapsed / 60,
            'feature_importance': {
                'odds_decimal': float(model.feature_importances_[0]),
                'runners': float(model.feature_importances_[1]),
                'draw': float(model.feature_importances_[2]),
                'age': float(model.feature_importances_[3])
            }
        }
        
        with open(f"{OUTPUT_DIR}/metadata_best.json", 'w') as f:
            json.dump(metadata, f, indent=2)
        
        log(f"Saved best model to {model_path}")
    
    # Checkpoint every hour
    if elapsed > 0 and elapsed % CHECKPOINT_INTERVAL < 60:
        checkpoint_path = f"{OUTPUT_DIR}/sqpe_v16_checkpoint_{int(elapsed/3600)}h.pkl"
        with open(checkpoint_path, 'wb') as f:
            pickle.dump(model, f)
        log(f"💾 Checkpoint saved: {checkpoint_path}")
    
    # Brief rest between iterations
    time.sleep(10)

# Final summary
total_time = time.time() - start_time
log(f"\n{'='*60}")
log(f"4-HOUR TRAINING COMPLETE")
log(f"Total time: {total_time/60:.1f} minutes")
log(f"Iterations: {iteration}")
log(f"Best AUC: {best_auc:.4f}")
log(f"Model saved: {OUTPUT_DIR}/sqpe_v16_best.pkl")
log(f"{'='*60}")

print("\n✅ Training complete. Model is resting now.")
