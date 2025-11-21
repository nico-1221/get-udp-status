# UDP Monitor

UDP ソケットの Recv-Q と drops を監視し、CSV ファイルに記録するツールです。

## 概要

このツールは、`ss` コマンドを使用して UDP ソケットの状態を 1 秒間隔で監視し、パケットドロップ数やバッファ使用量を記録します。カメラからの UDP ストリームの安定性を確認する際に有効です。

## 必要な環境

- Python 3.x
- `ss` コマンド（Linux 標準）
- pandas, matplotlib（可視化スクリプト用）

## インストール

### 1. 仮想環境の作成とアクティベート

```bash
cd get-udp-status/get-udp-status/
python3 -m venv .venv
source .venv/bin/activate
```

### 2. 必要なパッケージのインストール

```bash
pip install pandas matplotlib
```

または、requirements.txt がある場合：

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本的な使い方

```bash
# 仮想環境をアクティベート
source .venv/bin/activate

# すべての UDP ソケットを監視
python3 udp_monitor.py output.csv

# 特定の IP アドレスのみ監視（カメラの IP を指定）
python3 udp_monitor.py output.csv 192.168.20.2
```

### コマンドライン引数

```bash
python3 udp_monitor.py [出力CSVファイル名] [フィルタリングするIPアドレス]
```

- **第1引数（オプション）**: 出力する CSV ファイル名
  - 省略した場合: `ss_log_YYYYMMDD_HHMMSS.csv` が自動生成されます
- **第2引数（オプション）**: 監視対象の IP アドレス
  - 省略した場合: すべての UDP ソケットを監視します

### 使用例

```bash
# 例1: berth1a カメラ（192.168.20.22）の UDP を監視
python3 udp_monitor.py ss_log_berth1a.csv 192.168.20.22

# 例2: berth1b カメラ（192.168.20.23）の UDP を監視
python3 udp_monitor.py ss_log_berth1b.csv 192.168.20.23

# 例3: 複数カメラを同時監視（IP フィルタなし）
python3 udp_monitor.py ss_log_all.csv

# 例4: ファイル名を自動生成
python3 udp_monitor.py
```

### 監視の停止

**Ctrl+C** を押すと、安全に監視を終了し CSV ファイルが保存されます。

```
Logging started. Output file: ss_log_berth1a.csv
Filtering by IP: 192.168.20.22
Press Ctrl+C to stop.
^C
Logging stopped by user. CSV saved.
```

## 出力ファイル形式

CSV ファイルには以下の情報が記録されます：

| カラム名 | 説明 |
|---------|------|
| timestamp | 記録日時（例: 2025-11-21 14:30:45） |
| local_address | ローカル IP アドレス |
| local_port | ローカルポート番号 |
| drops | パケットドロップ数（累積） |
| skmem_rb | ソケット受信バッファ使用量（バイト） |

### サンプル出力

```csv
timestamp,local_address,local_port,drops,skmem_rb
2025-11-21 14:30:45,192.168.20.22,5000,0,0
2025-11-21 14:30:46,192.168.20.22,5000,0,131072
2025-11-21 14:30:47,192.168.20.22,5000,5,262144
2025-11-21 14:30:48,192.168.20.22,5000,12,393216
```

## ログの可視化

監視ログを可視化するスクリプトが用意されています。

### 可視化スクリプトの使用方法

```bash
# 仮想環境がアクティベートされていることを確認
source .venv/bin/activate

# CSV ファイルを可視化
python3 visualize_udp_drops.py ss_log_berth1a.csv
```

### 出力グラフ

以下の2つのグラフが生成されます：

1. **UDP Drops Over Time**: パケットドロップ数の時系列推移
   - ポートごとに色分けされたグラフ
   - パケットロスの発生タイミングを視覚的に確認

2. **Socket Buffer Usage (skmem_rb)**: ソケット受信バッファの使用量推移
   - バッファの使用状況を監視
   - バッファオーバーフローの予兆を検出

### グラフの保存

グラフは自動的に以下のファイル名で保存されます：

```
udp_drops_visualization_YYYYMMDD_HHMMSS.png
```

### 可視化の実行例

```bash
# 監視ログを生成
python3 udp_monitor.py ss_log_test.csv 192.168.20.22

# （Ctrl+Cで停止後）可視化
python3 visualize_udp_drops.py ss_log_test.csv

# 出力例
Reading CSV file: ss_log_test.csv
Found 1200 records
Unique ports: [5000, 5001]
Visualization saved: udp_drops_visualization_20251121_143045.png
```

## 自動化スクリプト

### 10分間の自動監視スクリプト

Docker コンテナと連携して自動監視を行うスクリプト例：

```bash
#!/bin/bash
# filepath: get_udp_log.sh

set -e

echo "=== Starting test sequence ==="

# 1. UDP monitor を起動（バックグラウンド）
echo "[1/3] Starting UDP monitor..."
get-udp-status/get-udp-status/.venv/bin/python3 \
  get-udp-status/get-udp-status/udp_monitor.py \
  ss_log_test.csv 192.168.20.22 &
UDP_PID=$!
echo "UDP monitor started with PID: $UDP_PID"

# 起動確認
sleep 2
if ps -p $UDP_PID > /dev/null; then
    echo "UDP monitor is running"
else
    echo "ERROR: UDP monitor failed to start"
    exit 1
fi

# 2. virtual-director を起動
echo "[2/3] Starting virtual-director..."
docker compose up -d virtual-director
sleep 5

# 3. virtual-director-client を起動
echo "[3/3] Starting virtual-director-client..."
docker compose up -d virtual-director-client

# 4. 10分待機
echo "Waiting for 10 minutes..."
for i in {1..10}; do
    echo "  ${i}/10 minutes elapsed..."
    sleep 60
done

# 5. UDP monitor を停止
echo "Stopping UDP monitor (PID: $UDP_PID)..."
kill $UDP_PID 2>/dev/null || echo "UDP monitor already stopped"

# 6. Docker コンテナを停止
echo "Stopping Docker containers..."
docker compose down

echo "=== Test sequence completed ==="
```

実行方法：

```bash
chmod +x get_udp_log.sh
./get_udp_log.sh
```

## トラブルシューティング

### `ss` コマンドが見つからない

```bash
# Ubuntu/Debian
sudo apt-get install iproute2

# CentOS/RHEL
sudo yum install iproute
```

### pandas/matplotlib がインストールされていない

```bash
source .venv/bin/activate
pip install pandas matplotlib
```

### ModuleNotFoundError が発生する

仮想環境がアクティベートされていない、またはパッケージがインストールされていません：

```bash
# 仮想環境をアクティベート
source .venv/bin/activate

# パッケージを確認
pip list | grep pandas
pip list | grep matplotlib

# インストールされていない場合
pip install pandas matplotlib
```

### 権限エラー

`ss` コマンドは通常のユーザー権限で実行可能ですが、一部の情報には root 権限が必要な場合があります：

```bash
sudo python3 udp_monitor.py output.csv 192.168.20.22
```

## 応用例

### 長時間監視

```bash
# 24時間監視（バックグラウンド実行）
nohup python3 udp_monitor.py ss_log_24h.csv 192.168.20.22 > monitor.log 2>&1 &

# プロセス確認
ps aux | grep udp_monitor

# 停止
pkill -f udp_monitor.py
```

### 複数カメラの同時監視

```bash
# ターミナル1: berth1a
python3 udp_monitor.py ss_log_berth1a.csv 192.168.20.22

# ターミナル2: berth1b
python3 udp_monitor.py ss_log_berth1b.csv 192.168.20.23
```

### 定期的な可視化

```bash
# 監視と可視化を自動化
python3 udp_monitor.py ss_log.csv 192.168.20.22 &
sleep 600  # 10分待機
pkill -f udp_monitor.py
python3 visualize_udp_drops.py ss_log.csv
```

## ファイル構成

```
get-udp-status/
└── get-udp-status/
    ├── .venv/                      # Python仮想環境
    ├── udp_monitor.py              # UDP監視スクリプト
    ├── visualize_udp_drops.py      # 可視化スクリプト
    ├── requirements.txt            # 依存パッケージリスト
    ├── README.md                   # このファイル
    ├── ss_log_*.csv                # 監視ログ（自動生成）
    └── udp_drops_visualization_*.png  # 可視化グラフ（自動生成）
```

## ライセンス

このツールは社内使用を目的としています。
