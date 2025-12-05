import base64
from dataclasses import dataclass
from io import BytesIO
from typing import Any, Dict, Optional, Tuple, Union

from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    AutoProcessor,
    pipeline,
)
from huggingface_hub import login, snapshot_download

try:
    import ollama
except ImportError:
    ollama = None  # type: ignore

from .config_loader import ModelConfig


@dataclass
class LoadedTextModel:
    config: ModelConfig
    tokenizer: Any
    pipe: Any  # transformers pipeline


@dataclass
class LoadedVisionLanguageModel:
    config: ModelConfig
    processor: Any
    pipe: Any  # transformers pipeline


@dataclass
class LoadedOllamaTextModel:
    config: ModelConfig
    ollama_model_name: str


@dataclass
class LoadedOllamaVisionLanguageModel:
    config: ModelConfig
    ollama_model_name: str


def _ensure_hf_login() -> None:
    import os

    token = os.environ.get("HF_TOKEN")
    if token:
        # Suppress any interactive prompts
        login(token=token, add_to_git_credential=False)


def check_ollama_service() -> bool:
    """
    Check if Ollama service is running.
    Returns True if available, False otherwise.
    """
    if ollama is None:
        return False
    
    try:
        # Try to list models - this will fail if service is not running
        ollama.list()
        return True
    except Exception:  # noqa: BLE001
        return False


def ensure_ollama_model_available(ollama_model_name: str) -> None:
    """
    Stage 1 helper: ensure the Ollama model is available locally.
    If not found, pull it from Ollama registry.
    """
    if ollama is None:
        raise ImportError("Ollama library is not installed. Install it with: pip install ollama")
    
    print(f"[Stage 1] Checking Ollama model: {ollama_model_name}")
    try:
        # Check if model exists locally
        models = ollama.list()
        model_names = [m.get("name", "") for m in models.get("models", [])]
        
        # Check if exact match or if model name is a prefix (e.g., "llama2" matches "llama2:latest")
        found = any(
            name == ollama_model_name or name.startswith(f"{ollama_model_name}:")
            for name in model_names
        )
        
        if found:
            print(f"[Stage 1] Ollama model already available: {ollama_model_name}")
        else:
            print(f"[Stage 1] Pulling Ollama model: {ollama_model_name}")
            ollama.pull(ollama_model_name)
            print(f"[Stage 1] Ollama model ready: {ollama_model_name}")
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"Failed to ensure Ollama model '{ollama_model_name}' is available: {exc}") from exc


def ensure_model_available(model_cfg: ModelConfig) -> None:
    """
    Stage 1 helper: ensure the model weights are present in the local cache.
    Routes to Hugging Face or Ollama based on backend configuration.
    """
    if model_cfg.backend == "ollama":
        if not model_cfg.ollama_model_name:
            raise ValueError(f"Model '{model_cfg.id}' has backend='ollama' but missing ollama_model_name")
        ensure_ollama_model_available(model_cfg.ollama_model_name)
    elif model_cfg.backend == "huggingface":
        import os

        _ensure_hf_login()
        repo_id = model_cfg.hf_repo_id
        os.environ.setdefault("HF_HUB_ENABLE_HF_TRANSFER", "1")

        print(f"[Stage 1] Checking local cache for model: {repo_id}")
        try:
            # Fast check: will raise if snapshot is not in local cache.
            snapshot_download(repo_id=repo_id, local_files_only=True)
            print(f"[Stage 1] Model already cached: {repo_id}")
        except Exception:  # noqa: BLE001
            print(f"[Stage 1] Downloading model from Hugging Face: {repo_id}")
            snapshot_download(repo_id=repo_id)
            print(f"[Stage 1] Download complete: {repo_id}")
    else:
        raise ValueError(f"Unknown backend '{model_cfg.backend}' for model '{model_cfg.id}'. Must be 'huggingface' or 'ollama'.")


def load_text_model_ollama(model_cfg: ModelConfig) -> LoadedOllamaTextModel:
    """Load a text model via Ollama backend."""
    if model_cfg.backend != "ollama":
        raise ValueError(f"load_text_model_ollama() called for model with backend='{model_cfg.backend}'")
    if not model_cfg.ollama_model_name:
        raise ValueError(f"Model '{model_cfg.id}' missing ollama_model_name")
    
    return LoadedOllamaTextModel(config=model_cfg, ollama_model_name=model_cfg.ollama_model_name)


def load_text_model(model_cfg: ModelConfig, device: str = "cpu") -> Union[LoadedTextModel, LoadedOllamaTextModel]:
    """Load a text model, routing to Hugging Face or Ollama based on backend."""
    if model_cfg.backend == "ollama":
        return load_text_model_ollama(model_cfg)
    elif model_cfg.backend == "huggingface":
        _ensure_hf_login()

        tokenizer = AutoTokenizer.from_pretrained(model_cfg.hf_repo_id)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token

        text_pipe = pipeline(
            task="text-generation",
            model=AutoModelForCausalLM.from_pretrained(model_cfg.hf_repo_id),
            tokenizer=tokenizer,
            device=device,
        )

        return LoadedTextModel(config=model_cfg, tokenizer=tokenizer, pipe=text_pipe)
    else:
        raise ValueError(f"Unknown backend '{model_cfg.backend}' for model '{model_cfg.id}'")


def load_vision_language_model_ollama(model_cfg: ModelConfig) -> LoadedOllamaVisionLanguageModel:
    """Load a vision-language model via Ollama backend."""
    if model_cfg.backend != "ollama":
        raise ValueError(f"load_vision_language_model_ollama() called for model with backend='{model_cfg.backend}'")
    if not model_cfg.ollama_model_name:
        raise ValueError(f"Model '{model_cfg.id}' missing ollama_model_name")
    if not model_cfg.is_multimodal:
        raise ValueError(f"Model '{model_cfg.id}' is not marked as multimodal")
    
    return LoadedOllamaVisionLanguageModel(config=model_cfg, ollama_model_name=model_cfg.ollama_model_name)


def load_vision_language_model(model_cfg: ModelConfig, device: str = "cpu") -> Union[LoadedVisionLanguageModel, LoadedOllamaVisionLanguageModel]:
    """Load a vision-language model, routing to Hugging Face or Ollama based on backend."""
    if model_cfg.backend == "ollama":
        return load_vision_language_model_ollama(model_cfg)
    elif model_cfg.backend == "huggingface":
        _ensure_hf_login()

        processor = AutoProcessor.from_pretrained(model_cfg.hf_repo_id)
        # Use a generic image-to-text style pipeline if available.
        vl_pipe = pipeline(
            task="image-to-text",
            model=model_cfg.hf_repo_id,
            processor=processor,
            device=device,
        )

        return LoadedVisionLanguageModel(config=model_cfg, processor=processor, pipe=vl_pipe)
    else:
        raise ValueError(f"Unknown backend '{model_cfg.backend}' for model '{model_cfg.id}'")


def _pil_to_base64(image: Any) -> str:
    """Convert PIL Image to base64 string for Ollama API."""
    buffered = BytesIO()
    image.save(buffered, format="JPEG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    return img_str


def generate_text_ollama(
    model: LoadedOllamaTextModel,
    prompt: str,
    max_new_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
) -> Tuple[str, int, int, int]:
    """Generate text using Ollama backend.
    
    Note: Ollama automatically uses GPU/NPU if available. Device selection
    is handled by Ollama service, not by this code. For AMD GPU/NPU support,
    ensure ROCm drivers are installed and Ollama is configured for AMD.
    """
    if ollama is None:
        raise ImportError("Ollama library is not installed. Install it with: pip install ollama")
    
    cfg = model.config
    max_new_tokens = max_new_tokens or cfg.max_new_tokens
    temperature = temperature if temperature is not None else cfg.temperature
    top_p = top_p if top_p is not None else cfg.top_p

    # Prepare options for Ollama API
    options: Dict[str, Any] = {}
    if max_new_tokens:
        options["num_predict"] = max_new_tokens
    if temperature is not None:
        options["temperature"] = temperature
    if top_p is not None:
        options["top_p"] = top_p

    # Call Ollama API
    # NOTE: Ollama automatically uses GPU/NPU if detected - no device parameter needed.
    # For AMD GPU/NPU: Ollama support is limited (primarily supports NVIDIA CUDA).
    # If GPU is not detected, Ollama will use CPU automatically.
    response = ollama.chat(
        model=model.ollama_model_name,
        messages=[{"role": "user", "content": prompt}],
        options=options,
    )

    generated_text = response["message"]["content"]

    # Extract token counts if available
    eval_count = response.get("eval_count")  # Output tokens
    prompt_eval_count = response.get("prompt_eval_count")  # Input tokens

    if eval_count is not None and prompt_eval_count is not None:
        input_tokens = int(prompt_eval_count)
        new_tokens = int(eval_count)
        total_tokens = input_tokens + new_tokens
    else:
        # Fallback: estimate tokens (approximate: 1 token ≈ 0.75 words)
        input_words = len(prompt.split())
        output_words = len(generated_text.split())
        input_tokens = int(input_words * 1.3)
        new_tokens = int(output_words * 1.3)
        total_tokens = input_tokens + new_tokens

    return generated_text, input_tokens, new_tokens, total_tokens


def generate_text(
    model: Union[LoadedTextModel, LoadedOllamaTextModel],
    prompt: str,
    max_new_tokens: Optional[int] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
) -> Tuple[str, int, int, int]:
    """Generate text, routing to Hugging Face or Ollama based on model type."""
    if isinstance(model, LoadedOllamaTextModel):
        return generate_text_ollama(model, prompt, max_new_tokens, temperature, top_p)
    elif isinstance(model, LoadedTextModel):
        cfg = model.config
        max_new_tokens = max_new_tokens or cfg.max_new_tokens
        temperature = temperature if temperature is not None else cfg.temperature
        top_p = top_p if top_p is not None else cfg.top_p

        inputs = model.tokenizer(prompt, return_tensors="pt")
        input_len = inputs["input_ids"].shape[-1]

        outputs = model.pipe(
            prompt,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
            do_sample=True,
            pad_token_id=model.tokenizer.pad_token_id,
        )
        generated_text = outputs[0]["generated_text"]

        output_ids = model.tokenizer(generated_text, return_tensors="pt")["input_ids"]
        output_len = output_ids.shape[-1]
        new_tokens = max(0, output_len - input_len)

        return generated_text, int(input_len), int(new_tokens), int(output_len)
    else:
        raise TypeError(f"Unsupported model type: {type(model)}")


def generate_image_to_text_ollama(
    model: LoadedOllamaVisionLanguageModel,
    image: Any,
    prompt: str,
    max_new_tokens: Optional[int] = None,
) -> Tuple[str, int]:
    """Generate text from image using Ollama backend."""
    if ollama is None:
        raise ImportError("Ollama library is not installed. Install it with: pip install ollama")
    
    cfg = model.config
    max_new_tokens = max_new_tokens or cfg.max_new_tokens

    # Convert PIL Image to base64
    base64_image = _pil_to_base64(image)

    # Prepare options
    options: Dict[str, Any] = {}
    if max_new_tokens:
        options["num_predict"] = max_new_tokens

    # Call Ollama API with image
    # Note: Ollama expects images as a list in the message content
    response = ollama.chat(
        model=model.ollama_model_name,
        messages=[{"role": "user", "content": prompt, "images": [base64_image]}],
        options=options,
    )

    generated_text = response["message"]["content"]

    # Extract token count if available
    eval_count = response.get("eval_count")
    if eval_count is not None:
        token_count = int(eval_count)
    else:
        # Fallback: estimate tokens
        token_count = int(len(generated_text.split()) * 1.3)

    return generated_text, token_count


def generate_image_to_text(
    model: Union[LoadedVisionLanguageModel, LoadedOllamaVisionLanguageModel],
    image: Any,
    prompt: str,
    max_new_tokens: Optional[int] = None,
) -> Tuple[str, int]:
    """Generate text from image, routing to Hugging Face or Ollama based on model type."""
    if isinstance(model, LoadedOllamaVisionLanguageModel):
        return generate_image_to_text_ollama(model, image, prompt, max_new_tokens)
    elif isinstance(model, LoadedVisionLanguageModel):
        cfg = model.config
        max_new_tokens = max_new_tokens or cfg.max_new_tokens

        outputs = model.pipe(
            image,
            prompt=prompt,
            max_new_tokens=max_new_tokens,
        )
        # Many image-to-text pipelines return a list of dicts with "generated_text"
        if isinstance(outputs, list) and outputs and "generated_text" in outputs[0]:
            text = outputs[0]["generated_text"]
        else:
            text = str(outputs)

        # Approximate token count using a basic whitespace split if tokenizer is unavailable.
        token_count = int(len(text.split()))
        return text, token_count
    else:
        raise TypeError(f"Unsupported model type: {type(model)}")


def estimate_model_params(model_cfg: ModelConfig) -> Optional[float]:
    # Placeholder for future logic (e.g., querying model card or config).
    # For now, return None and allow JSON to carry null.
    _ = model_cfg
    return None


