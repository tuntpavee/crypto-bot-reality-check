"""Phase 4: forecast with pre-trained Kronos (no fine-tuning) on candles after 2025-08-17 only.

Runs on the Ubuntu host in .venv-kronos (the GPU is not reachable from Docker there):
  .venv-kronos/bin/python kronos_eval.py <mini|small|base> <1h|1d> [n_coins=10] [batch=40]

Origins: 1h every 12 hours forecasting the next 12 candles; 1d every day forecasting the next 7.
The model sees only the 512 candles before the origin. A forecast is the mean of 5 samples
(T=1.0, top_p=0.9, the README's settings), with a fixed seed per batch so a rerun is identical.
Writes results/phase4/kronos_<model>_<tf>.parquet, one row per (pair, origin, step), and a
_meta.json with seconds per forecast and peak VRAM.
"""
import os, sys, json, time
import numpy as np
import pandas as pd
import torch

B = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, B + '/dl/Kronos')
from model import Kronos, KronosTokenizer, KronosPredictor  # noqa: E402

name, tf = sys.argv[1], sys.argv[2]
n_coins = int(sys.argv[3]) if len(sys.argv) > 3 else 10
batch = int(sys.argv[4]) if len(sys.argv) > 4 else 40
CUTOFF = pd.Timestamp('2025-08-17', tz='UTC')   # model training data ends before this
END = pd.Timestamp('2026-12-15', tz='UTC')
LOOKBACK, SAMPLES = 512, 5
step, pred_len, freq = {'1h': (12, 12, pd.Timedelta(hours=1)), '1d': (1, 7, pd.Timedelta(days=1))}[tf]
tok_id = 'NeoQuasar/Kronos-Tokenizer-2k' if name == 'mini' else 'NeoQuasar/Kronos-Tokenizer-base'

pairs = json.load(open(f'{B}/user_data/pairs_period_D.json'))[:n_coins]
data = {}
for p in pairs:
    d = pd.read_feather(f'{B}/user_data/data/binance/{p.replace("/", "_")}-{tf}.feather')
    d['date'] = pd.to_datetime(d['date'], utc=True)
    data[p] = d.set_index('date')[['open', 'high', 'low', 'close', 'volume']].astype('float64')

def local(repo):  # weights fetched by curl into dl/kronos_models/ (see logs/phase4_models.log); else from the Hub
    d = f'{B}/dl/kronos_models/{repo.split("/")[1]}'
    return d if os.path.exists(d + '/model.safetensors') else repo


tokenizer = KronosTokenizer.from_pretrained(local(tok_id))
model = Kronos.from_pretrained(local(f'NeoQuasar/Kronos-{name}'))
model.eval(); tokenizer.eval()
pred = KronosPredictor(model, tokenizer, device='cuda:0', max_context=LOOKBACK)
torch.cuda.reset_peak_memory_stats()

jobs = []  # (pair, origin): context is the LOOKBACK candles that open before origin
origin = CUTOFF
while origin + freq * pred_len <= END:
    for p in pairs:
        d = data[p]
        i = d.index.searchsorted(origin)
        if i >= LOOKBACK and i + pred_len <= len(d) and d.index[i] == origin \
                and d.index[i - LOOKBACK] == origin - freq * LOOKBACK:  # no gaps in context
            jobs.append((p, origin, i))
    origin += freq * step
print(name, tf, len(jobs), 'forecasts', flush=True)

rows, gen_sec = [], 0.0
for b in range(0, len(jobs), batch):
    chunk = jobs[b:b + batch]
    xs, xts, yts = [], [], []
    for p, o, i in chunk:
        d = data[p]
        xs.append(d.iloc[i - LOOKBACK:i].reset_index(drop=True))
        xts.append(pd.Series(d.index[i - LOOKBACK:i]))
        yts.append(pd.Series(pd.date_range(o, periods=pred_len, freq=freq)))
    torch.manual_seed(b); np.random.seed(b)
    torch.cuda.synchronize(); t = time.time()
    out = pred.predict_batch(xs, xts, yts, pred_len=pred_len, T=1.0, top_p=0.9, sample_count=SAMPLES, verbose=False)
    torch.cuda.synchronize(); gen_sec += time.time() - t
    for (p, o, i), f in zip(chunk, out):
        d = data[p]; last = d['close'].iloc[i - 1]
        for h in range(pred_len):
            rows.append((p, o, h + 1, last, float(f['close'].iloc[h]), d['close'].iloc[i + h]))
    if b // batch % 20 == 0:
        print(f'{b + len(chunk)}/{len(jobs)} {gen_sec / (b + len(chunk)):.3f} s/forecast', flush=True)

os.makedirs(f'{B}/results/phase4', exist_ok=True)
df = pd.DataFrame(rows, columns=['pair', 'origin', 'h', 'last_close', 'pred_close', 'actual_close'])
df.to_parquet(f'{B}/results/phase4/kronos_{name}_{tf}.parquet')
meta = {'model': name, 'tf': tf, 'pairs': pairs, 'forecasts': len(jobs), 'pred_len': pred_len, 'lookback': LOOKBACK,
        'samples': SAMPLES, 'batch': batch, 'sec_per_forecast': round(gen_sec / max(len(jobs), 1), 4),
        'gen_sec_total': round(gen_sec), 'peak_vram_gb': round(torch.cuda.max_memory_allocated() / 1e9, 2),
        'gpu': torch.cuda.get_device_name(0), 'torch': torch.__version__}
json.dump(meta, open(f'{B}/results/phase4/kronos_{name}_{tf}_meta.json', 'w'), indent=1)
print(meta)
