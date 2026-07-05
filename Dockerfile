# 1. Use an official, stable locked version of Python
FROM python:3.11-slim-bookworm

# 2. Set the working directory inside the container
WORKDIR /app

# 3. Install essential Linux build frameworks required to compile C++ dependencies like grpcio
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# 4. Copy only the requirements first
COPY requirements.txt .

# 5. Force pip to upgrade and install your requirements seamlessly
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

# 6. Copy the rest of your local application code
COPY . .

# 7. Expose port 8000
EXPOSE 8000

# 8. Start the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]