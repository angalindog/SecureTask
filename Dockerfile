# SecureTask: imagen de demostración (no es un despliegue de producción).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SECURETASK_HOST=0.0.0.0

WORKDIR /app

# Usuario sin privilegios: la aplicación no debe correr como root.
RUN groupadd --system securetask \
    && useradd --system --gid securetask --home-dir /app --no-create-home securetask

COPY requirements.txt .
# Hallazgo del laboratorio (pip-audit): el pip de la imagen base tenía vulnerabilidades conocidas.
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY app.py security.py ./
COPY templates ./templates
COPY static ./static

# instance/ guarda claves y base: es lo único que el usuario de la app puede escribir.
# El código queda de root y solo de lectura (hallazgo del laboratorio: antes era de securetask).
RUN mkdir -p /app/instance \
    && chown securetask:securetask /app/instance \
    && chmod 700 /app/instance

USER securetask
EXPOSE 5000

# Servidor de desarrollo con TLS autofirmado, igual que en el laboratorio.
# Para producción se necesitaría un proxy TLS y un servidor WSGI real.
CMD ["python", "app.py"]
