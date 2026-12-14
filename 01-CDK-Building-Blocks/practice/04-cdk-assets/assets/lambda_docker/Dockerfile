FROM public.ecr.aws/lambda/python:3.11

# Copy only the relevant function code to the lambda
COPY handler.py greeting.py ${LAMBDA_TASK_ROOT}/

CMD [ "handler.lambda_handler" ]
