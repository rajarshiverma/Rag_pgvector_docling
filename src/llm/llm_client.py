import requests
import json
import google.generativeai as genai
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
import concurrent.futures
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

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
            genai.configure(api_key=GEMINI_API_KEY)
            self.model = genai.GenerativeModel('gemini-flash-latest')
            logger.info("Initialized Gemini client with model: gemini-flash-latest")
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

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(requests.RequestException)
    )
    def _generate_ollama(self, prompt: str) -> Generator[str, None, None]:
        """Generate response using Ollama API. Retries on failure."""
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

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=6),
        retry=retry_if_exception_type(Exception)
    )
    def _generate_gemini(self, prompt: str) -> Generator[str, None, None]:
        """Generate response using Google Gemini API."""
        try:
            response = self.model.generate_content(prompt, stream=True)
            for chunk in response:
                if chunk.text:
                    yield chunk.text
        except Exception as e:
            logger.error(f"Gemini API Error: {e}")
            raise e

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

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=6)
    )
    def decompose_query(self, query: str) -> List[str]:
        """
        Decomposes a complex query into sub-queries.
        Returns a list of sub-queries (strings).
        """
        prompt = f"""You are an expert at breaking down complex questions into simple, retrieval-friendly sub-questions.
Break down the following user query into 2-4 distinct sub-questions that can be answered independently.
Output ONLY the sub-questions, one per line. Do not number them.

Query: {query}

Sub-questions:"""
        
        # We need a non-streaming response for this
        full_response = ""
        if self.provider == "ollama":
            # Helper for non-streaming Ollama call
            url = f"{self.base_url}/api/generate"
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False
            }
            try:
                response = requests.post(url, json=payload)
                response.raise_for_status()
                full_response = response.json()['response']
            except Exception as e:
                logger.error(f"Failed to decompose query: {e}")
                return [query] # Fallback to original query
        elif self.provider == "gemini":
             try:
                response = self.model.generate_content(prompt)
                full_response = response.text
             except Exception as e:
                logger.error(f"Gemini Decomposition Error: {e}")
                return [query]
        else:
             return [query]

        sub_queries = [line.strip() for line in full_response.split('\n') if line.strip()]
        logger.info(f"Decomposed '{query}' into: {sub_queries}")
        return sub_queries

    def get_answer_non_streaming(self, query: str, context_chunks: List[Dict]) -> str:
        """Helper to get full answer string (for synthesis step)."""
        # Re-use generate_answer but consume the generator
        return "".join(list(self.generate_answer(query, context_chunks)))

