#!/usr/bin/env python3
# udp_monitor.py
# 目的: UDPソケットのRecv-Qとdropsを1秒間隔でCSVに保存
# Ctrl+Cで安全終了してメッセージ表示
# 実行方法: python3 udp_monitor.py [output.csv] [カメラIP]
# 例: python3 udp_monitor.py ss_log.csv 192.168.20.2

import subprocess
import csv
import time
import sys
import re
from datetime import datetime

OUTPUT_FILE = sys.argv[1] if len(sys.argv) > 1 else f"ss_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
FILTER_IP = sys.argv[2] if len(sys.argv) > 2 else None  # カメラのIPアドレスでフィルタリング
INTERVAL = 1  # 秒

# CSVヘッダ作成
with open(OUTPUT_FILE, mode="w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["timestamp", "local_address", "local_port", "drops", "skmem_rb"])

def parse_ss_output():
    """
    ss -u -a -m の出力を解析して
    UDPソケットごとに drops と skmem rb を抽出
    """
    try:
        result = subprocess.run(["ss", "-u", "-a", "-m"], capture_output=True, text=True, check=True)
        output = result.stdout
    except subprocess.CalledProcessError:
        return []

    lines = output.strip().split("\n")
    records = []
    i = 0

    while i < len(lines):
        line = lines[i]
        
        # ヘッダー行をスキップ
        if line.startswith("State") or line.startswith("Netid"):
            i += 1
            continue
        
        # ソケット情報行（Local Address:Port を含む）
        if ":" in line and not line.strip().startswith("skmem"):
            # Local Address:Port を取得
            m = re.search(r'(\S+):(\S+)', line)
            if m:
                local_addr = m.group(1)
                local_port = m.group(2)
                
                # 次の行がskmem行かチェック
                drops = 0
                rb = 0
                if i + 1 < len(lines) and "skmem" in lines[i + 1]:
                    skmem_line = lines[i + 1]
                    # rb値を抽出
                    m_rb = re.search(r'rb(\d+)', skmem_line)
                    if m_rb:
                        rb = int(m_rb.group(1))
                    # drops値を抽出
                    m_d = re.search(r'[,\(]d(\d+)', skmem_line)
                    if m_d:
                        drops = int(m_d.group(1))
                    i += 1  # skmem行をスキップ
                
                # カメラIPでフィルタリング（指定されている場合）
                if FILTER_IP is None or local_addr == FILTER_IP:
                    records.append((local_addr, local_port, drops, rb))
        
        i += 1

    return records

def main():
    print(f"Logging started. Output file: {OUTPUT_FILE}")
    if FILTER_IP:
        print(f"Filtering by IP: {FILTER_IP}")
    print("Press Ctrl+C to stop.")
    try:
        while True:
            # 読みやすい形式のタイムスタンプ（例: 2025-11-19 12:34:56）
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            records = parse_ss_output()
            with open(OUTPUT_FILE, mode="a", newline="") as f:
                writer = csv.writer(f)
                for rec in records:
                    writer.writerow([timestamp, rec[0], rec[1], rec[2], rec[3]])
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        print("\nLogging stopped by user. CSV saved.")

if __name__ == "__main__":
    main()
