import pytest
from moto import mock_aws
import boto3
from src.aws_service import AWSService
import io

@mock_aws
def test_s3_upload():
    bucket_name = "test-bucket"
    file_name = "test.txt"
    content = b"hello world"
    
    s3 = boto3.client("s3", region_name="us-east-1")
    s3.create_bucket(Bucket=bucket_name)
    
    service = AWSService(region="us-east-1")
    file_obj = io.BytesIO(content)
    
    success, message = service.upload_file_to_s3(file_obj, bucket_name, file_name)
    
    assert success is True
    
    # Verify upload
    response = s3.get_object(Bucket=bucket_name, Key=file_name)
    assert response['Body'].read() == content

@mock_aws
def test_dynamodb_list():
    table_name = "test-table"
    region = "us-east-1"
    
    db = boto3.resource("dynamodb", region_name=region)
    db.create_table(
        TableName=table_name,
        KeySchema=[{'AttributeName': 'id', 'KeyType': 'HASH'}],
        AttributeDefinitions=[{'AttributeName': 'id', 'AttributeType': 'S'}],
        ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
    )
    table = db.Table(table_name)
    table.put_item(Item={'id': '1', 'name': 'Item 1'})
    
    service = AWSService(region=region)
    success, items = service.list_dynamodb_items(table_name)
    
    assert success is True
    assert len(items) == 1
    assert items[0]['name'] == 'Item 1'
