FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN npm ci && npm run build

ENV FLAXON_ENV=production \
    FLAXON_DEBUG=0

CMD ["bash", "scripts/start.sh"]
