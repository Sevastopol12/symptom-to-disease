import pandas as pd
import numpy as np
import transformers
from transformers import RobertaModel, PhobertTokenizer
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
import py_vncorenlp
from gensim.models import KeyedVectors
from sklearn.base import BaseEstimator, TransformerMixin
import re 
import regex
import os

# Transformer
class TextTransformer(BaseEstimator, TransformerMixin):
    def __init__(self, model_base='w2v', vncore=True, tfidf=None, pooling='mean', state='static'):
        self.model_base = model_base
        self.tfidf = tfidf
        self.vncore = vncore
        self.pooling = pooling
        self.state = state
        
        
    def fit(self, X, y):
        return self
    
    
    def transform(self, X):
        sentences = [self.ProcessText(text=x) for x in X]
        
        if self.model_base == 'w2v': 
            model = Phow2vVectorizer(model_config=r"M:\Python\symptom_disease\utils\word2vec_vi_words_300dims.txt")
            transformed_X = np.vstack([
                model.transform(sentence=sentence, 
                                vncore=self.vncore, 
                                pooling=self.pooling, 
                                tfidf_weight=self.tfidf) 
                for sentence in sentences])
        
        elif self.model_base == 'phobert': 
            model = PhobertVectorizer(model_config=r"vinai/phobert-base-v2")
            transformed_X = np.vstack([
                model.transform(sentence=sentence, 
                                vncore=self.vncore, 
                                pooling=self.pooling, 
                                tfidf_weight=self.tfidf,
                                state=self.state) 
                for sentence in sentences])
                
        return transformed_X


    def ProcessText(self, text):
        text = self._normalizeText(text=text)
        text = self._removeDuplicates(corpus=text)
        return text
    

    def _normalizeText(self, text):
        text = re.sub(pattern=r"(u200a) | (\xa0)", repl=" ", string=text)
        text = re.sub(pattern=r"\b(?![uU]\b)[a-zA-Z]\b", repl=" ", string=text) # Remove standalone character but not u or U <3
        text = re.sub(pattern=r"\.", repl=" ", string=text) # Remove dots
        text = re.sub(pattern=r"[~!@#$%^&*()<>?,/'\";:\{\[\]\}+=\_\-\*\+]", repl="", string=text) # Remove puncs
        text = regex.sub(pattern=r"\b(\w*\d+\w*)\b", repl="", string=text) # Remove numerical stop-word
        text = re.sub(pattern=r'\b(\w)\1*\b\s*', repl='', string=text) # Remove duplicated character
        
        # Normalize sentences
        text = regex.sub(r'(\p{Lu})', r'. \1', text) # Adding dot before uppercased letters
        text = re.sub(pattern=r"(  +)", repl=" ", string=text) # Remove trailing spaces
        
        # Tone normalization
        dict_map = {
        "òa": "oà",
        "Òa": "Oà",
        "ÒA": "OÀ",
        "óa": "oá",
        "Óa": "Oá",
        "ÓA": "OÁ",
        "ỏa": "oả",
        "Ỏa": "Oả",
        "ỎA": "OẢ",
        "õa": "oã",
        "Õa": "Oã",
        "ÕA": "OÃ",
        "ọa": "oạ",
        "Ọa": "Oạ",
        "ỌA": "OẠ",
        "òe": "oè",
        "Òe": "Oè",
        "ÒE": "OÈ",
        "óe": "oé",
        "Óe": "Oé",
        "ÓE": "OÉ",
        "ỏe": "oẻ",
        "Ỏe": "Oẻ",
        "ỎE": "OẺ",
        "õe": "oẽ",
        "Õe": "Oẽ",
        "ÕE": "OẼ",
        "ọe": "oẹ",
        "Ọe": "Oẹ",
        "ỌE": "OẸ",
        "ùy": "uỳ",
        "Ùy": "Uỳ",
        "ÙY": "UỲ",
        "úy": "uý",
        "Úy": "Uý",
        "ÚY": "UÝ",
        "ủy": "uỷ",
        "Ủy": "Uỷ",
        "ỦY": "UỶ",
        "ũy": "uỹ",
        "Ũy": "Uỹ",
        "ŨY": "UỸ",
        "ụy": "uỵ",
        "Ụy": "Uỵ",
        "ỤY": "UỴ",
        }

        for i, j in dict_map.items():
            text = text.replace(i, j)
        
        return text.lower()


    def _removeDuplicates(self, corpus, split_char="."):
        # Remove duplicated sentence
        sentences = set([text.strip().lower() for text in corpus.split(split_char)])
        sentences = ' '.join([sentence for sentence in sentences if len(sentence.strip()) > 1])
        
        # Clean single text
        sentences = ' '.join([word for word in sentences.split(' ') if ((len(word.strip()) > 1) or (word =='u'))])
        return sentences


# Vectorizer
try:
    SEGMENTOR = py_vncorenlp.VnCoreNLP(
                    save_dir=r"M:\Python\symptom_disease\utils\vncorenlp",
                    annotators=['wseg'],
                    max_heap_size="-Xmx500m"
                )
except ValueError:pass

os.chdir(r"M:\Python\symptom_disease")

class PhobertVectorizer():
    _vncore_segmentor = SEGMENTOR
    
    def __init__(self, model_config=r"vinai/phobert-base-v2", corpus=None, segmentor=None):
        self.model_config = model_config
        
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.embedding_model = RobertaModel.from_pretrained(model_config)
        self.tokenizer = PhobertTokenizer.from_pretrained(model_config)
        
        if (segmentor is None):
            if (self._vncore_segmentor is None):
                self._vncore_segmentor = py_vncorenlp.VnCoreNLP(
                    save_dir=r"M:\Python\symptom_disease\utils\vncorenlp",
                    annotators=['wseg'],
                    max_heap_size="-Xmx500m")
                
            self.segmentor = self._vncore_segmentor or segmentor
                
        else: self.segmentor = segmentor
        
        if corpus is not None and len(corpus) > 0: 
            self.addCorpus(corpus=corpus)
            
        else: self.tfidf = None
        

    def transform(self, sentence: str, pooling :str='mean', state: str='static', vncore: bool=False, tfidf_weight: bool=False) -> np.array:
        """
        Transform raw text data into vector representations suitable for ML models
        
        This function convert a sentence into a vector using PhoBERT with optional TF-IDF weighting and pooling strategies
        
        Args:
            sentence (str): The input sentence to transform
            pooling (str, optional): The pooling method to use. Acceptable values are:
                - 'mean': Compute the mean pooling of the token representations
                - 'cls': Use the [CLS] token representation
                Default is 'mean'
                
            state (str, optional): The state of the vectors when using mean pooling. Acceptable values are:
                - 'static': Use static (pre-trained) word embeddings
                - 'context': Use contextual embeddings from the model
                Note: This parameter is ignored if pooling == 'cls'. Default is 'static'
                
            vncore (bool, optional): If True, applies VnCoreNLP to segment the sentence. This resulted in 
            sub-word concatenation (ex: converting "căng thẳng" to "căng_thẳng"). Default is False
                
            tfidf_weight (bool, optional): If True, applies TF-IDF weighting to the token embeddings. Default is False
        
        Returns:
            numpy.ndarray: An array containing the sentence embedding. Expected shape is (1, hidden_dim)
                        where hidden_dim typically is 768 or the dimensionality of the model's hidden states
        """
        # Preprocess text with VnCoreNLP
        if vncore == True:
            sentence = ' '.join(self.segmentor.word_segment(sentence))
        
        tokenized = self.tokenizer(text=sentence, padding='max_length', truncation=True, max_length=256, return_tensors='pt')
        tokenized = {key: value.to(self.device) for key, value in tokenized.items()}
            
        # Mean pooling with attention mask
        if pooling == 'mean':
            # Select embedding type based on state: context-sensitive or static word embeddings
            if state == 'context': 
                hidden_states = self.embedding_model(**tokenized).last_hidden_state
            
            # For static word embeddings, use output from the model's first layer (embedding layer)
            elif state == 'static': 
                hidden_states = self.embedding_model.embeddings.word_embeddings(tokenized["input_ids"])
            
            #  TF-IDF Weighting
            if tfidf_weight:                 
                tfidf_vector = self.tfidf.transform([sentence])
                
                # Convert tokens back to words for weight lookup
                word_tokens = self.tokenizer.convert_ids_to_tokens(tokenized['input_ids'][0])
                token_weights = []
                
                for token in word_tokens:
                    idx = self.tfidf.vocabulary_.get(token, None)
                    if idx is not None: token_weights.append(tfidf_vector[0, idx])
                    else: token_weights.append(float(0.0))
                    
                # Convert list of weights to a tensor and adjust shape to match hidden_states
                token_weights = torch.tensor(token_weights).unsqueeze(0).unsqueeze(-1).to(self.device) # shape: (1, seq_len, 1)
                hidden_states *= token_weights
                
            # Mean Pooling using the attention mask to ignore padded tokens
            mask_expanded = tokenized['attention_mask'].unsqueeze(-1).expand(hidden_states.size())  
            sum_embeddings = torch.sum(hidden_states * mask_expanded, dim=1)
            valid_tokens = mask_expanded.sum(dim=1)
            valid_tokens = torch.clamp(valid_tokens, min=1)
            mean_embedding = sum_embeddings / valid_tokens 
            sentence_embedding = mean_embedding.detach().cpu().numpy()
            
            return sentence_embedding

        # For CLS pooling, directly use the representation of the [CLS] token
        # No need to re-weight [CLS] tokens as these tokens were already weighted by the attention mechanism
        elif pooling == 'cls':  
            hidden_states = self.embedding_model(**tokenized).last_hidden_state
            cls_embedding = hidden_states[:, 0, :]
            return cls_embedding.detach().cpu().numpy()
        
        return self.embedding_model.embeddings.word_embeddings(tokenized["input_ids"]).mean(dim=1).detach().cpu().numpy()
    
    
    def Embedding(self, iterable_obj, pooling: str='mean', state:str ='static', vncore: bool=False, tfidf_weight:bool=False) -> pd.DataFrame:
        return np.vstack([self.transform(sentence=sentence, 
                                         state=state,
                                         pooling=pooling, 
                                         vncore=vncore, 
                                         tfidf_weight=tfidf_weight) 
                          for sentence in iterable_obj])
    
    
    def addCorpus(self, corpus):
        corpus =corpus.apply(lambda x: ' '.join(self.segmentor.word_segment(x)))
        self.tfidf =  TfidfVectorizer(ngram_range=(1,2))
        self.tfidf.fit_transform(corpus)
        
        return self
    
    
    
class Phow2vVectorizer():
    _vncore_segmentor = SEGMENTOR
    
    def __init__(self, model_config:str, corpus=None, segmentor=None):    
        self.model_config = model_config    
        if (segmentor is None):
            if (self._vncore_segmentor is None):
                self._vncore_segmentor = py_vncorenlp.VnCoreNLP(
                    save_dir=r"M:\Python\symptom_disease\utils\vncorenlp",
                    annotators=['wseg'],
                    max_heap_size="-Xmx500m")
                
            self.segmentor = self._vncore_segmentor or segmentor
                
        else: self.segmentor = segmentor
        
        if corpus is not None and len(corpus) > 0: 
            self.addCorpus(corpus=corpus)
        else: self.tfidf = None
        
        self.phow2v = KeyedVectors.load_word2vec_format(self.model_config, binary=False)
        

    def transform(self, sentence: str, pooling: str='mean', vncore: bool=True, tfidf_weight: bool=False):
        # Preprocess text with VnCoreNLP
        if vncore:
            sentence = ' '.join(self.segmentor.word_segment(sentence))
        
        # Get sentence vector using mean-pooling method
        word_tokens = sentence.split(' ')
        valid_words_tokens = [w for w in word_tokens if w in self.phow2v]
        
        if len(valid_words_tokens) < 1: return np.zeros((1, 300))
            
        # Embedding matrix for each valid token
        embedding = np.array([self.phow2v[word] for word in valid_words_tokens])
        
        # TF-IDF weighting
        if tfidf_weight:
            tfidf_vector = self.tfidf.transform([sentence])
            token_weights = []
                
            for token in valid_words_tokens:
                idx = self.tfidf.vocabulary_.get(token, None)
                if idx is not None: token_weights.append(tfidf_vector[0, idx])
                else: token_weights.append(float(0.0))
            
            # Convert list of weights to an array and adjust shape to match embedding vector
            token_weights = np.array(token_weights).reshape(-1, 1) # shape: (seq_len, 1)
            embedding *= token_weights
            
        embedding = np.mean(embedding, axis=0).reshape(-1)
        return embedding
    
    
    def Embedding(self, iterable_obj, vncore=False, tfidf_weight=False) -> np.array:
        return np.vstack([self.transform(sentence=sentence, 
                                         vncore=vncore, 
                                         tfidf_weight=tfidf_weight) 
                          for sentence in iterable_obj])
    
    
    def addCorpus(self, corpus):
        corpus =corpus.apply(lambda x: ' '.join(self.segmentor.word_segment(x)))
        self.tfidf =  TfidfVectorizer(ngram_range=(1,2))
        self.tfidf.fit_transform(corpus)
        
        return self




    

