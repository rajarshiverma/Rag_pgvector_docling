import requests
import json
# import google.generativeai as genai  # Commented for now
# import boto3  # Commented for now
from typing import List, Dict, Generator
from src.config import (
    LLM_PROVIDER, 
    OLLAMA_MODEL, 
    OLLAMA_BASE_URL,
    GEMINI_API_KEY,
    AWS_REGION,
    BEDROCK_MODEL_ID
)
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class LLMClient:
    def __init__(self):
        self.provider = LLM_PROVIDER.lower()
        
        if self.provider == "ollama":
            self.base_url = OLLAMA_BASE_URL
            self.model = OLLAMA_MODEL
            logger.info(f"Initialized Ollama client with model: {self.model}")
        elif self.provider == "gemini":
            if not GEMINI_API_KEY:
                raise ValueError("GEMINI_API_KEY is not set")
            # genai.configure(api_key=GEMINI_API_KEY)
            # self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
            raise NotImplementedError("Gemini is currently commented out. Set LLM_PROVIDER=ollama")
        elif self.provider == "bedrock":
            # self.bedrock_client = boto3.client('bedrock-runtime', region_name=AWS_REGION)
            # self.model_id = BEDROCK_MODEL_ID
            raise NotImplementedError("Bedrock is currently commented out. Set LLM_PROVIDER=ollama")
        else:
            raise ValueError(f"Unknown LLM_PROVIDER: {self.provider}")

    def generate_answer(self, query: str, context_chunks: List[Dict]) -> Generator[str, None, None]:
        """
        Generates an answer based on the query and retrieved context chunks.
        Yields chunks of the response (streaming).
        """
        
        # Construct the context string
        context_text = "\n\n".join([
            f"Source: {c['metadata'].get('source', 'Unknown')}\nContent: {c['content']}" 
            for c in context_chunks
        ])
        
        prompt = f"""You are a helpful assistant for a RAG (Retrieval-Augmented Generation) system.
Use the following context to answer the user's question. 
If the answer is not in the context, say you don't know.

Context:
{context_text}

Question: 
{query}

Answer:"""

        if self.provider == "ollama":
            yield from self._generate_ollama(prompt)
        elif self.provider == "gemini":
            yield from self._generate_gemini(prompt)
        elif self.provider == "bedrock":
            yield from self._generate_bedrock(prompt)

    def _generate_ollama(self, prompt: str) -> Generator[str, None, None]:
        """Generate response using Ollama API."""
        logger.info(f"Calling Ollama API with model: {self.model}")
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": True
        }
        
        response = requests.post(url, json=payload, stream=True)
        response.raise_for_status()
        
        for line in response.iter_lines():
            if line:
                chunk = json.loads(line)
                if 'response' in chunk:
                    yield chunk['response']

    def _generate_gemini(self, prompt: str) -> Generator[str, None, None]:
        """Generate response using Google Gemini API."""
        # response = self.model.generate_content(prompt, stream=True)
        # for chunk in response:
        #     if chunk.text:
        #         yield chunk.text
        raise NotImplementedError("Gemini is commented out")

    def _generate_bedrock(self, prompt: str) -> Generator[str, None, None]:
        """Generate response using AWS Bedrock API."""
        # body = json.dumps({
        #     "anthropic_version": "bedrock-2023-05-31",
        #     "max_tokens": 2048,
        #     "messages": [{"role": "user", "content": prompt}],
        #     "temperature": 0.7,
        # })
        # 
        # response = self.bedrock_client.invoke_model_with_response_stream(
        #     modelId=self.model_id,
        #     body=body
        # )
        # 
        # for event in response['body']:
        #     chunk = json.loads(event['chunk']['bytes'])
        #     if chunk['type'] == 'content_block_delta':
        #         yield chunk['delta']['text']
        raise NotImplementedError("Bedrock is commented out")
