# Деплой Telegram Shop Bot на Render.com

## 📋 Пошаговая инструкция

### Шаг 1: Регистрация на Render.com
1. Перейдите на https://render.com
2. Нажмите **Get Started** → **Sign up**
3. Войдите через **GitHub** (рекомендуется)
4. Карта **НЕ нужна** для бесплатного тарифа

### Шаг 2: Подготовка репозитория
1. Загрузите код на GitHub:
   ```bash
   cd d:\telegram-bot-shop
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin <ваш_репозиторий>
   git push -u origin main
   ```

### Шаг 3: Создание PostgreSQL на Render
1. В панели Render нажмите **New → PostgreSQL**
2. Настройки:
   - **Name:** `telegram-shop-db`
   - **Region:** Frankfurt (EU-Central)
   - **Plan:** Free
3. Дождитесь создания БД (2-3 минуты)
4. Скопируйте **Internal Database URL**

### Шаг 4: Создание бесплатного Redis (Upstash)
1. Перейдите на https://upstash.com
2. Нажмите **Sign up** (через GitHub)
3. Создайте Redis:
   - **Name:** `telegram-shop-redis`
   - **Region:** Frankfurt
   - **Plan:** Free (10K команд/день)
4. Скопируйте:
   - `UPSTASH_REDIS_REST_URL` → извлеките хост и порт
   - `UPSTASH_REDIS_REST_TOKEN` → пароль

### Шаг 5: Деплой бота на Render
1. В Render нажмите **New → Web Service**
2. Подключите ваш GitHub репозиторий
3. Настройки:
   - **Name:** `telegram-shop-bot`
   - **Region:** Frankfurt
   - **Branch:** main
   - **Root Directory:** (пусто)
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt && alembic upgrade head`
   - **Start Command:** `python -m app.main`
   - **Plan:** Free

4. **Environment Variables** (добавьте вручную):
   ```
   BOT_TOKEN=ваш_токен_от_BotFather
   ADMIN_IDS=ваш_telegram_id
   POSTGRES_HOST=<из_БД_Render>
   POSTGRES_PORT=5432
   POSTGRES_DB=telegram_shop
   POSTGRES_USER=postgres
   POSTGRES_PASSWORD=<пароль_от_БД>
   REDIS_HOST=<из_Upstash>
   REDIS_PORT=6379
   REDIS_DB=0
   PAYMENT_PROVIDER_TOKEN=ваш_токен_оплаты
   LOG_LEVEL=INFO
   ```

5. Нажмите **Deploy Web Service**

### Шаг 6: Проверка
1. Откройте **Logs** в панели Render
2. Должно появиться: `Бот запущен в режиме polling`
3. Откройте вашего бота в Telegram и отправьте `/start`

---

## 🔄 Альтернатива: Деплой через render.yaml (Blueprint)

1. В Render перейдите в **Blueprints**
2. Нажмите **New Blueprint Instance**
3. Выберите ваш репозиторий
4. Render автоматически создаст все сервисы из `render.yaml`
5. Заполните переменные окружения (BOT_TOKEN, ADMIN_IDS и т.д.)
6. Нажмите **Apply**

---

## ⚠️ Важные моменты

### Бесплатные лимиты Render:
- **PostgreSQL:** 1 ГБ хранилища, 90 дней жизни (потом нужно пересоздать)
- **Worker:** 750 часов/мес (достаточно для 24/7)
- **При неактивности** — сервис "засыпает", первый запрос будет медленным

### Для продакшена:
- Обновите PostgreSQL до платного тарифа (от $7/мес)
- Используйте внешний Redis (Upstash, Redis Cloud)
- Настройте мониторинг логов

---

## 🐛 Troubleshooting

### Бот не запускается:
- Проверьте логи в панели Render
- Убедитесь, что все переменные окружения заполнены
- Проверьте подключение к БД (POSTGRES_HOST и т.д.)

### Ошибка подключения к Redis:
- Убедитесь, что Upstash Redis активен
- Проверьте REDIS_HOST, REDIS_PORT, REDIS_PASSWORD

### Alembic миграции не применяются:
- В Build Command добавьте: `alembic upgrade head`
- Или запустите вручную через Render Shell

---

## 📞 Поддержка
При проблемах обращайтесь к документации:
- Render: https://render.com/docs
- Upstash Redis: https://upstash.com/docs
