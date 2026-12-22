# Immagine dello swarm cerebrale (FA-15). Si costruisce dalla cartella del pacchetto:
#   docker build -f docker/Dockerfile -t swarm-cerebrale .
# Il codice appartiene a root e l'app gira con un utente normale: gli agenti non possono modificarlo.
FROM python:3.14-slim
LABEL org.opencontainers.image.source="https://github.com/rigeneproject/local_swarm" \
      org.opencontainers.image.description="Swarm cerebrale: agenti locali su Ollama, guidati dal browser" \
      org.opencontainers.image.licenses="MIT"
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt
COPY LICENSE VERSIONE avvia.py ./
COPY docker/avvio.py ./
COPY swarm ./swarm
RUN python -m compileall -q swarm avvia.py avvio.py && mkdir -p /dati && chown 1000:1000 /dati
ENV SWARM_CONTENITORE=1 SWARM_DATI=/dati HOME=/tmp PYTHONUNBUFFERED=1
USER 1000:1000
VOLUME /dati
EXPOSE 8766
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8766/', timeout=4)"]
CMD ["python", "avvio.py"]
