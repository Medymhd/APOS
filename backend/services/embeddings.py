"""
Vector Embedding Service
OpenAI Embeddings API with semantic caching via Redis Stack
"""

import hashlib
import json
import pickle
from typing import Optional, List

import numpy as np
import redis.asyncio as redis
from openai import AsyncOpenAI

from core.config import settings


class EmbeddingService:
    """Service for generating text embeddings using OpenAI"""
    
    # Default embedding model (text-embedding-3-small is cost-effective)
    DEFAULT_MODEL = "text-embedding-3-small"
    # Dimension for text-embedding-3-small
    DIMENSIONS = 1536
    
    def __init__(self, model: str = None, api_key: str = None):
        self.client = AsyncOpenAI(api_key=api_key or settings.OPENAI_API_KEY)
        self.model = model or self.DEFAULT_MODEL
        self.dimensions = self.DIMENSIONS
    
    async def generate(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Input text to embed
            
        Returns:
            List of floats representing the embedding vector
        """
        response = await self.client.embeddings.create(
            model=self.model,
            input=text,
            dimensions=self.dimensions,
        )
        
        return response.data[0].embedding
    
    async def generate_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts
        
        Args:
            texts: List of input texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        embeddings = []
        
        # Process in batches of 100 (API limit)
        for i in range(0, len(texts), 100):
            batch = texts[i:i + 100]
            
            response = await self.client.embeddings.create(
                model=self.model,
                input=batch,
                dimensions=self.dimensions,
            )
            
            # Sort by index to maintain order
            sorted_embeddings = sorted(
                response.data, 
                key=lambda x: x.index
            )
            embeddings.extend([e.embedding for e in sorted_embeddings])
        
        return embeddings
    
    def compute_similarity(
        self, 
        embedding1: List[float], 
        embedding2: List[float]
    ) -> float:
        """
        Compute cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score (0 to 1)
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        return float(dot_product / (norm1 * norm2))


class SemanticCache:
    """Redis-based semantic cache for embedding queries"""
    
    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or settings.REDIS_URL
        self._redis: Optional[redis.Redis] = None
        self.default_ttl = 86400  # 24 hours
    
    async def get_redis(self) -> redis.Redis:
        """Lazy initialization of Redis connection"""
        if self._redis is None:
            self._redis = redis.from_url(self.redis_url, decode_responses=False)
        return self._redis
    
    def _hash_embedding(self, embedding: List[float]) -> str:
        """
        Create a short hash from embedding for cache key
        
        Args:
            embedding: Embedding vector
            
        Returns:
            16-character hex hash
        """
        # Convert to bytes and take first 16 bytes for efficient hashing
        embedding_bytes = np.array(embedding, dtype=np.float32).tobytes()
        return hashlib.sha256(embedding_bytes).hexdigest()[:16]
    
    async def get(
        self, 
        embedding: List[float], 
        prefix: str = "sem"
    ) -> Optional[any]:
        """
        Get cached response for embedding
        
        Args:
            embedding: Query embedding vector
            prefix: Cache key prefix
            
        Returns:
            Cached value or None if not found
        """
        redis_client = await self.get_redis()
        cache_key = f"cache:{prefix}:{self._hash_embedding(embedding)}"
        
        cached = await redis_client.get(cache_key)
        if cached:
            return pickle.loads(cached)
        return None
    
    async def set(
        self,
        embedding: List[float],
        value: any,
        ttl: int = None,
        prefix: str = "sem"
    ) -> None:
        """
        Cache response with embedding
        
        Args:
            embedding: Query embedding vector
            value: Value to cache
            ttl: Time to live in seconds
            prefix: Cache key prefix
        """
        redis_client = await self.get_redis()
        cache_key = f"cache:{prefix}:{self._hash_embedding(embedding)}"
        
        await redis_client.set(
            cache_key,
            pickle.dumps(value),
            ex=ttl or self.default_ttl
        )
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate all keys matching pattern
        
        Args:
            pattern: Redis key pattern (e.g., "cache:sem:*")
            
        Returns:
            Number of keys deleted
        """
        redis_client = await self.get_redis()
        
        keys = []
        async for key in redis_client.scan_iter(match=pattern):
            keys.append(key)
        
        if keys:
            return await redis_client.delete(*keys)
        return 0
    
    async def close(self):
        """Close Redis connection"""
        if self._redis:
            await self._redis.close()


class EmbeddingWithCache(EmbeddingService):
    """Embedding service with automatic semantic caching"""
    
    def __init__(self, model: str = None, api_key: str = None, cache_ttl: int = 86400):
        super().__init__(model, api_key)
        self.cache = SemanticCache()
        self.cache_ttl = cache_ttl
    
    async def generate(self, text: str, use_cache: bool = True) -> List[float]:
        """
        Generate embedding with optional caching
        
        Args:
            text: Input text to embed
            use_cache: Whether to use semantic cache
            
        Returns:
            Embedding vector
        """
        embedding = await super().generate(text)
        if not use_cache:
            return embedding

        cached = await self.cache.get(embedding)
        if cached is not None:
            return cached

        await self.cache.set(embedding, embedding, self.cache_ttl)
        return embedding
    
    async def close(self):
        """Close cache connection"""
        await self.cache.close()


# Singleton instances
_embedding_service: Optional[EmbeddingService] = None
_embedding_with_cache: Optional[EmbeddingWithCache] = None


def get_embedding_service() -> EmbeddingService:
    """Get singleton embedding service instance"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service


def get_embedding_with_cache() -> EmbeddingWithCache:
    """Get singleton embedding service with caching"""
    global _embedding_with_cache
    if _embedding_with_cache is None:
        _embedding_with_cache = EmbeddingWithCache()
    return _embedding_with_cache
