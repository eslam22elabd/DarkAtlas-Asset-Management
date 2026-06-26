# Using version 3.10 of Python
FROM python:3.10-slim

# Defining the working directory inside the container
WORKDIR /app

# Installing essential system libraries (so that psycopg2 works without issues)
RUN apt-get update && apt-get install -y libpq-dev gcc

# Copying and installing the requirements file
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the remaining project files.
COPY . .

# Starting the server
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]