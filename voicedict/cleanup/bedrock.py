import logging, time
import boto3
from botocore.exceptions import ClientError
from ..prompts import CLEANUP_SYSTEM_PROMPT, with_vocab_hint


class BedrockCleanup:
    def __init__(self, region="us-east-1", model_id="us.amazon.nova-lite-v1:0"):
        self.client = boto3.client("bedrock-runtime", region_name=region)
        self.model_id = model_id

    def clean(self, text: str, vocab_hint: str = "") -> str:
        if not text.strip():
            return text
        content = with_vocab_hint(text, vocab_hint)
        for attempt in range(3):
            try:
                resp = self.client.converse(
                    modelId=self.model_id,
                    system=[{"text": CLEANUP_SYSTEM_PROMPT}],
                    messages=[{"role": "user", "content": [{"text": content}]}],
                    inferenceConfig={"maxTokens": 1024, "temperature": 0.2, "topP": 0.9},
                )
                return resp["output"]["message"]["content"][0]["text"].strip()
            except ClientError as e:
                code = e.response["Error"]["Code"]
                if code == "ThrottlingException" and attempt < 2:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                logging.error("Bedrock %s: %s", code, e)
                raise
