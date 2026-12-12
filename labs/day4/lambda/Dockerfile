# AWS Lambda 용 Python 3.12 기본 이미지
FROM public.ecr.aws/lambda/python:3.12

COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

COPY app.py model.joblib model_info.json ${LAMBDA_TASK_ROOT}/

CMD ["app.handler"]
