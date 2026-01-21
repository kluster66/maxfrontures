import boto3
from botocore.exceptions import ClientError

class AWSService:
    def __init__(self, profile=None, region=None):
        self.session = boto3.Session(profile_name=profile, region_name=region)
        self.s3_client = self.session.client('s3')
        self.dynamodb_client = self.session.client('dynamodb')
        self.dynamodb_resource = self.session.resource('dynamodb')

    def upload_file_to_s3(self, file_obj, bucket, object_name):
        """Uploads a file to an S3 bucket."""
        try:
            self.s3_client.upload_fileobj(file_obj, bucket, object_name)
            return True, "Upload Successful"
        except ClientError as e:
            return False, str(e)

    def list_dynamodb_items(self, table_name):
        """Lists items from a DynamoDB table."""
        try:
            table = self.dynamodb_resource.Table(table_name)
            response = table.scan()
            return True, response.get('Items', [])
        except ClientError as e:
            return False, str(e)
