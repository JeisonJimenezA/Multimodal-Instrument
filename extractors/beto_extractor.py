"""
BETO Text Embedding Extractor for Spanish Text Analysis.

This module provides text embeddings using BETO (Bidirectional Encoder
Representations from Transformers for Spanish), a BERT model trained
specifically for Spanish language.

Key Features:
    - 768-dimensional embeddings for Spanish text
    - Uses [CLS] token for sentence-level representation
    - Automatic GPU/CPU detection
    - Optimized for utterance-level text embedding

Author: Jeison Jimenez
Date: May 2026
"""

import os
import numpy as np
from typing import Optional
import warnings
warnings.filterwarnings('ignore')


class BETOExtractor:
    """
    Text embedding extractor using BETO (Spanish BERT).

    This class provides an interface for generating text embeddings using
    the BETO model (dccuchile/bert-base-spanish-wwm-cased). It produces
    768-dimensional vectors that capture semantic meaning of Spanish text.

    Attributes:
        device (str): Computing device ('cuda' or 'cpu')
        tokenizer: BETO tokenizer instance
        model: BETO model instance
    """

    MODEL_NAME = "dccuchile/bert-base-spanish-wwm-cased"
    EMBEDDING_DIM = 768

    def __init__(self, device='auto'):
        """
        Initialize the BETO text embedding extractor.

        Args:
            device (str): Computing device ('auto', 'cuda', or 'cpu')
        """
        self.device = self._setup_device(device)
        self.tokenizer = None
        self.model = None

        self._load_model()

        print(f"[INFO] BETOExtractor initialized:")
        print(f"       Model: {self.MODEL_NAME}")
        print(f"       Device: {self.device}")
        print(f"       Embedding dimension: {self.EMBEDDING_DIM}")

    def _setup_device(self, device: str) -> str:
        """
        Determine the computing device.

        Args:
            device (str): Requested device ('auto', 'cuda', or 'cpu')

        Returns:
            str: Selected device name
        """
        if device == 'auto':
            try:
                import torch
                if torch.cuda.is_available():
                    return 'cuda'
                else:
                    return 'cpu'
            except ImportError:
                return 'cpu'
        elif device == 'cuda':
            try:
                import torch
                if torch.cuda.is_available():
                    return 'cuda'
                else:
                    print("[WARNING] CUDA requested but not available, falling back to CPU")
                    return 'cpu'
            except ImportError:
                print("[WARNING] PyTorch not found, falling back to CPU")
                return 'cpu'
        else:
            return 'cpu'

    def _load_model(self):
        """
        Load the BETO model and tokenizer.

        Raises:
            ImportError: If transformers is not installed
            Exception: If model loading fails
        """
        try:
            from transformers import AutoTokenizer, AutoModel
            import torch

            print(f"[INFO] Loading BETO model...")

            self.tokenizer = AutoTokenizer.from_pretrained(self.MODEL_NAME)
            self.model = AutoModel.from_pretrained(self.MODEL_NAME)

            # Set to evaluation mode
            self.model.eval()

            # Move to GPU if available
            if self.device == 'cuda':
                self.model = self.model.cuda()
                print("[INFO] BETO model loaded on GPU")
            else:
                print("[INFO] BETO model loaded on CPU")

        except ImportError:
            raise ImportError(
                "transformers not installed. Install with:\n"
                "  pip install transformers\n"
            )
        except Exception as e:
            raise Exception(f"Failed to load BETO model: {e}")

    def get_embeddings(self, text: str) -> Optional[np.ndarray]:
        """
        Get BETO embeddings for text.

        Uses the [CLS] token embedding as the sentence-level representation,
        which captures the overall semantic meaning of the input text.

        Args:
            text (str): Input text (Spanish)

        Returns:
            numpy.ndarray: 768-dimensional embedding vector, or None if failed
        """
        if self.tokenizer is None or self.model is None:
            print("[WARNING] BETO model not loaded")
            return None

        # Skip empty or invalid text
        if not text or text.strip() == "" or text == "[no speech detected]":
            return None

        try:
            import torch

            # Tokenize
            inputs = self.tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=512,
                padding=True
            )

            # Move to GPU if model is on GPU
            if self.device == 'cuda':
                inputs = {k: v.cuda() for k, v in inputs.items()}

            # Get embeddings
            with torch.no_grad():
                outputs = self.model(**inputs)

            # Use [CLS] token embedding (first token)
            embeddings = outputs.last_hidden_state[:, 0, :].cpu().numpy()[0]

            return embeddings

        except Exception as e:
            print(f"[WARNING] Failed to get BETO embeddings: {e}")
            return None

    def get_embeddings_batch(self, texts: list) -> list:
        """
        Get BETO embeddings for multiple texts.

        Args:
            texts (list): List of input texts (Spanish)

        Returns:
            list: List of 768-dimensional embedding vectors (None for failed texts)
        """
        return [self.get_embeddings(text) for text in texts]

    def is_available(self) -> bool:
        """
        Check if the BETO model is loaded and available.

        Returns:
            bool: True if model is ready, False otherwise
        """
        return self.tokenizer is not None and self.model is not None


def main():
    """
    Test the BETOExtractor with sample Spanish text.
    """
    import argparse

    parser = argparse.ArgumentParser(
        description='Test BETO text embedding extractor'
    )
    parser.add_argument('--text', default="Hola, me siento muy bien hoy.",
                       help='Spanish text to embed')

    args = parser.parse_args()

    # Initialize extractor
    extractor = BETOExtractor()

    # Get embeddings
    embeddings = extractor.get_embeddings(args.text)

    if embeddings is not None:
        print("\n" + "="*60)
        print("BETO EMBEDDING RESULT")
        print("="*60)
        print(f"\nInput text: {args.text}")
        print(f"Embedding shape: {embeddings.shape}")
        print(f"Embedding (first 10 dims): {embeddings[:10]}")
        print(f"Embedding norm: {np.linalg.norm(embeddings):.4f}")
    else:
        print("\n[ERROR] Failed to generate embeddings")


if __name__ == "__main__":
    main()
