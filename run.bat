if ! command -v python &> /dev/null; then
    echo "Python не установлен. Пожалуйста, установите Python 3.8+"
    exit 1
fi

echo "Python найден: $(python --version)"
echo ""

# Переход в папку Python
cd "$(dirname "$0")/implementations/python"

echo "📦 Установка зависимостей..."
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✅ Зависимости успешно установлены"
else
    echo "❌ Ошибка при установке зависимостей"
    exit 1
fi

echo ""
echo "=========================================="
echo "🚀 Запуск API сервера..."
echo "=========================================="
echo ""
echo "📍 API будет доступен по адресу:"
echo "   - REST API: http://localhost:8000"
echo "   - Swagger UI: http://localhost:8000/docs"
echo "   - ReDoc: http://localhost:8000/redoc"
echo ""
echo "💡 Совет: Откройте фронтенд в другом браузере:"
echo "   - Фронтенд: http://localhost:3000/index-advanced.html"
echo ""
echo "Для запуска фронтенда в другом терминале выполните:"
echo "   python -m http.server 3000"
echo ""
echo "=========================================="
echo ""

# Запуск API
python app.py
