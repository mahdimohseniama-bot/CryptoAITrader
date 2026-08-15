#!/data/data/com.termux/files/usr/bin/bash
PROJECT_DIR="$HOME/CryptoAITrader"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_NAME="CryptoAITrader_backup_${TIMESTAMP}.tar.gz"
DOWNLOADS_DIR="/sdcard/Download"

echo ">>> Creating local backup..."
cd "$PROJECT_DIR"
mkdir -p backups

# فشرده‌سازی پروژه بدون پوشه بکاپ و گیت
tar --exclude='./backups' --exclude='./.git' -czf "backups/$BACKUP_NAME" .

# کپی کردن به پوشه دانلود گوشی برای دسترسی راحت‌تر
if [ -d "$DOWNLOADS_DIR" ]; then
    cp "backups/$BACKUP_NAME" "$DOWNLOADS_DIR/"
    echo ">>> Backup saved to Downloads: $DOWNLOADS_DIR/$BACKUP_NAME"
else
    echo ">>> Backup saved to: $PROJECT_DIR/backups/$BACKUP_NAME"
fi
