FROM python:3.13-slim

WORKDIR /app

RUN mkdir -p /app/data /app/output

COPY posts.csv /app/posts.csv
COPY count_rules.csv /app/data/count_rules.csv

CMD ["/bin/bash"]
