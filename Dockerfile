FROM julia:1.11-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-venv python3-dev g++ \
    libgl1 libegl1 libxkbcommon0 libfontconfig1 libdbus-1-3 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
ENV JULIA_DEPOT_PATH=/opt/julia JULIA_CPU_TARGET=generic QT_QPA_PLATFORM=offscreen
RUN julia -e 'using Pkg; Pkg.add(["HTTP","JSON3"]); Pkg.precompile()'
RUN python3 -m venv /opt/venv
COPY requirements.txt /app/
RUN /opt/venv/bin/pip install --no-cache-dir -r /app/requirements.txt
COPY cpp /app/cpp
RUN PYTHON=/opt/venv/bin/python bash /app/cpp/build.sh
COPY app.py pdf_reader.py engine.jl start.sh /app/
RUN useradd -m -u 1000 user && chown -R user /opt/julia /app
USER user
ENV HOME=/home/user
WORKDIR /app
EXPOSE 7860
CMD ["bash", "start.sh"]
