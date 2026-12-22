"""Modelo de embeddings pronto (multilingual-e5-small), executado com ONNX."""

from pathlib import Path

import numpy as np
import onnxruntime
from tokenizers import Tokenizer


class Embedder:
    def __init__(self, pasta: Path):
        self._tokenizer = Tokenizer.from_file(str(pasta / "tokenizer.json"))
        self._tokenizer.enable_truncation(max_length=128)
        # O e5 usa <pad> = 1; o preenchimento é ignorado pela máscara.
        self._tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        self._sessao = onnxruntime.InferenceSession(
            str(pasta / "model.onnx"), providers=["CPUExecutionProvider"]
        )
        self._entradas = {e.name for e in self._sessao.get_inputs()}

    def __call__(self, textos: list[str], lote: int = 64) -> np.ndarray:
        """Um vetor de norma 1 por texto: o produto entre dois é a similaridade."""
        # Textos de tamanho parecido no mesmo lote desperdiçam menos preenchimento.
        ordem = sorted(range(len(textos)), key=lambda i: len(textos[i]))
        partes = []
        for i in range(0, len(ordem), lote):
            # O e5 foi treinado com esse prefixo; sem ele a qualidade cai.
            tokens = self._tokenizer.encode_batch([f"query: {textos[j]}" for j in ordem[i:i + lote]])
            ids = np.array([t.ids for t in tokens], dtype=np.int64)
            mascara = np.array([t.attention_mask for t in tokens], dtype=np.int64)
            entrada = {"input_ids": ids, "attention_mask": mascara, "token_type_ids": np.zeros_like(ids)}
            saida = self._sessao.run(None, {k: v for k, v in entrada.items() if k in self._entradas})[0]
            media = (saida * mascara[..., None]).sum(1) / mascara.sum(1, keepdims=True)
            partes.append(media / np.linalg.norm(media, axis=1, keepdims=True))
        vetores = np.empty((len(textos), partes[0].shape[1]), dtype=np.float32)
        vetores[ordem] = np.concatenate(partes)
        return vetores
