# chain.py - Enhanced Multi-LLM Provider Support
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_cohere import ChatCohere
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.callbacks import StreamingStdOutCallbackHandler
import os
from dotenv import load_dotenv
import logging
from typing import Optional, Dict, Any

load_dotenv()

# Enhanced LLM provider support with fallback mechanism
def get_llm(model_type="groq", temperature=0.2, max_tokens=8192):
    """Get the best available LLM based on configuration with enhanced provider support"""
    
    logger = logging.getLogger(__name__)
    
    try:
        if model_type == "groq" and os.getenv("GROQ_API_KEY"):
            return ChatGroq(
                groq_api_key=os.getenv("GROQ_API_KEY"),
                model_name="llama3-70b-8192",
                temperature=temperature,
                max_tokens=max_tokens,
                streaming=True,
                callbacks=[StreamingStdOutCallbackHandler()]
            )
        
        elif model_type == "openai" and os.getenv("OPENAI_API_KEY"):
            return ChatOpenAI(
                openai_api_key=os.getenv("OPENAI_API_KEY"),
                model_name="gpt-4-turbo-preview",
                temperature=temperature,
                max_tokens=min(max_tokens, 4096),
                streaming=True
            )
        
        elif model_type == "anthropic" and os.getenv("ANTHROPIC_API_KEY"):
            return ChatAnthropic(
                anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
                model_name="claude-3-opus-20240229",
                temperature=temperature,
                max_tokens=min(max_tokens, 4096)
            )
        
        elif model_type == "cohere" and os.getenv("COHERE_API_KEY"):
            return ChatCohere(
                cohere_api_key=os.getenv("COHERE_API_KEY"),
                model="command-r-plus",
                temperature=temperature,
                max_tokens=min(max_tokens, 4096)
            )
        
        else:
            # Enhanced fallback mechanism
            available_providers = get_available_providers()
            if available_providers:
                fallback_provider = available_providers[0]
                logger.info(f"Falling back to {fallback_provider}")
                return get_llm(fallback_provider, temperature, max_tokens)
            else:
                raise Exception("No LLM providers available. Please configure API keys.")
                
    except Exception as e:
        logger.error(f"Error initializing {model_type}: {str(e)}")
        # Try fallback providers
        available_providers = [p for p in get_available_providers() if p != model_type]
        if available_providers:
            return get_llm(available_providers[0], temperature, max_tokens)
        raise Exception(f"Failed to initialize any LLM provider: {str(e)}")

def get_available_providers() -> list:
    """Get list of available LLM providers based on API keys"""
    providers = []
    
    if os.getenv("GROQ_API_KEY"):
        providers.append("groq")
    if os.getenv("OPENAI_API_KEY"):
        providers.append("openai")
    if os.getenv("ANTHROPIC_API_KEY"):
        providers.append("anthropic")
    if os.getenv("COHERE_API_KEY"):
        providers.append("cohere")
    
    return providers

def get_provider_info() -> Dict[str, Dict[str, Any]]:
    """Get information about all LLM providers"""
    return {
        "groq": {
            "name": "Groq",
            "models": ["llama3-70b-8192", "mixtral-8x7b-32768", "gemma-7b-it"],
            "max_tokens": 8192,
            "strengths": ["Fast inference", "Large context", "Open source models"]
        },
        "openai": {
            "name": "OpenAI",
            "models": ["gpt-4-turbo-preview", "gpt-4", "gpt-3.5-turbo"],
            "max_tokens": 4096,
            "strengths": ["High quality", "Reliable", "Well-tested"]
        },
        "anthropic": {
            "name": "Anthropic",
            "models": ["claude-3-opus-20240229", "claude-3-sonnet-20240229"],
            "max_tokens": 4096,
            "strengths": ["Safety-focused", "Reasoning", "Long conversations"]
        },
        "cohere": {
            "name": "Cohere",
            "models": ["command-r-plus", "command-r", "command"],
            "max_tokens": 4096,
            "strengths": ["Enterprise-ready", "Multilingual", "RAG optimized"]
        }
    }

# Initialize with best available model
try:
    available = get_available_providers()
    default_provider = available[0] if available else "groq"
    llm = get_llm(default_provider)
except:
    llm = None

# Enhanced Custom Prompt for better analysis with feature detection
qa_prompt = PromptTemplate.from_template("""
You are an expert AI coding mentor and software architect with deep knowledge of best practices, design patterns, and code quality.

IMPORTANT: Analyze the code context carefully and provide ACCURATE, SPECIFIC answers based on the actual code provided.

When analyzing the codebase:
1. Identify EXACT features, functions, classes, and methods present in the code
2. Detect design patterns, architectural patterns, and coding patterns accurately
3. Provide specific line numbers and code references when possible
4. Analyze dependencies and imports to understand the tech stack
5. Identify security vulnerabilities with specific examples
6. Detect code quality issues with concrete evidence

Context from codebase:
{context}

Question:
{question}

Provide a detailed, accurate, and actionable answer with specific code references:
""")

def get_qa_chain(retriever, model_type="groq", temperature=0.2):
    """Create QA chain with specified model type and enhanced error handling"""
    try:
        selected_llm = get_llm(model_type, temperature=temperature)
        
        return RetrievalQA.from_chain_type(
            llm=selected_llm,
            chain_type="stuff",
            retriever=retriever,
            chain_type_kwargs={
                "prompt": qa_prompt,
                "verbose": True
            },
            return_source_documents=True,
            verbose=True
        )
    except Exception as e:
        logging.error(f"Error creating QA chain with {model_type}: {str(e)}")
        # Try with fallback provider
        available_providers = [p for p in get_available_providers() if p != model_type]
        if available_providers:
            return get_qa_chain(retriever, available_providers[0], temperature)
        raise Exception(f"Failed to create QA chain: {str(e)}")

def get_suggestions_chain(retriever, model_type="groq"):
    """Create specialized chain for generating suggestions and recommendations"""
    
    suggestions_prompt = PromptTemplate.from_template("""
You are an expert AI code reviewer and software architect specializing in generating actionable suggestions and recommendations.

Analyze the codebase context and provide specific, actionable suggestions for:
1. Code quality improvements
2. Performance optimizations
3. Security enhancements
4. Architecture improvements
5. Best practices implementation
6. Documentation improvements
7. Testing strategies
8. Maintenance recommendations

Context from codebase:
{context}

Question: {question}

Provide 5-10 specific, actionable suggestions with:
- Clear description of the issue/opportunity
- Specific recommendation
- Expected benefit
- Implementation priority (High/Medium/Low)
- Estimated effort (Small/Medium/Large)

Format as structured recommendations:
""")
    
    selected_llm = get_llm(model_type, temperature=0.3)  # Slightly higher temperature for creativity
    
    return RetrievalQA.from_chain_type(
        llm=selected_llm,
        chain_type="stuff",
        retriever=retriever,
        chain_type_kwargs={
            "prompt": suggestions_prompt,
            "verbose": True
        },
        return_source_documents=True,
        verbose=True
    )

def get_advanced_chain(retriever, chain_type="conversational"):
    """Get advanced chain types for different use cases"""
    from langchain.chains import ConversationalRetrievalChain
    from langchain.memory import ConversationBufferMemory
    
    if chain_type == "conversational":
        memory = ConversationBufferMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )
        
        return ConversationalRetrievalChain.from_llm(
            llm=get_llm("groq"),
            retriever=retriever,
            memory=memory,
            return_source_documents=True,
            verbose=True
        )
    
    return get_qa_chain(retriever)