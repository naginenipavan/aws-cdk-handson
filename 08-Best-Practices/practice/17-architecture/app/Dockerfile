# PLACEHOLDER. The book's Dockerfile installs poetry deps and copies lambda/ (code 17.3).
FROM public.ecr.aws/lambda/python:3.11
COPY lambda/ ${LAMBDA_TASK_ROOT}/lambda/
CMD ["lambda.main.handler"]
