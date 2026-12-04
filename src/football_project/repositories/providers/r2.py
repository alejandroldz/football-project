"""Acceso a objetos persistentes de Cloudflare R2."""
import os
import shutil
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError


class R2Repository:
    def __init__(self, prefix=None):
        self.prefix = os.getenv("R2_PREFIX", "") if prefix is None else prefix
        self.bucket = os.environ["R2_BUCKET"]
        self.s3 = boto3.client(
            "s3",
            endpoint_url=os.environ["R2_ENDPOINT_URL"],
            region_name="auto",
            aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
            aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
            config=Config(
                connect_timeout=5,
                read_timeout=30,
                retries={"total_max_attempts": 2},
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )

    def head(self, key):
        try:
            return self.s3.head_object(Bucket=self.bucket, Key=self.prefix + key)
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] == 404:
                return None
            raise

    def put(self, key, body, info, **options):
        condition = {"IfMatch": info["ETag"]} if info else {"IfNoneMatch": "*"}
        return self.s3.put_object(Bucket=self.bucket, Key=self.prefix + key, Body=body, **condition, **options)

    def get(self, key, etag):
        return self.s3.get_object(Bucket=self.bucket, Key=self.prefix + key, IfMatch=etag)["Body"]

    def keys(self, prefix):
        for page in self.s3.get_paginator("list_objects_v2").paginate(
            Bucket=self.bucket, Prefix=self.prefix + prefix
        ):
            for item in page.get("Contents", []):
                yield item["Key"].removeprefix(self.prefix)

    def download(self, key, path):
        info = self.head(key)
        if info is None:
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.get(key, info["ETag"])) as body, path.open("wb") as file:
            shutil.copyfileobj(body, file)
        return info

    def upload(self, key, path, info):
        with path.open("rb") as file:
            return self.put(key, file, info)

    def keys(self, prefix):
        for page in self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix):
            for entry in page.get("Contents", []):
                yield entry["Key"]


@contextmanager
def local_file(storage, key, *, download=True):
    """Materializa un objeto temporalmente para reutilizar las reglas del CSV."""
    with TemporaryDirectory() as directory:
        path = Path(directory) / Path(key).name
        info = storage.download(key, path) if download else storage.head(key)
        yield path, info
