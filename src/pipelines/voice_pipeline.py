
from resemblyzer import VoiceEncoder, preprocess_wav
import numpy as np
import io
import librosa
import streamlit as st


@st.cache_resource
def load_voice_encoder():
    return VoiceEncoder()


def get_voice_embedding(audio_bytes):
    try:
        encoder = load_voice_encoder()

        audio, sr = librosa.load(
            io.BytesIO(audio_bytes),
            sr=16000
        )

        result = encoder.embed_utterance(
            audio,
            return_partials=False
        )
         
        # Handle the possible tuple return type
        if isinstance(result, tuple):
            result = result[0]

        embedding = np.asarray(result, dtype=np.float32)

        return embedding.reshape(-1).tolist()

    except Exception as e:
        st.error('voice recog error')
        return None
    
def identify_speaker(new_embedding,candiate_dict,threshold=0.65):
    if new_embedding is None or not candiate_dict:
        return None,0.0
    best_sid=None
    best_score=-1.0
    
    for sid,stored_embedding in candiate_dict.items():
        if stored_embedding :
            similarity=np.dot(new_embedding,stored_embedding)
            if similarity>best_score:
                best_score=similarity
                best_sid=sid
    if best_score>=threshold:
        return best_sid,best_score
    return None,best_score 

def process_bulk_audio(audio_bytes,candiates_dict,threshold=0.65):
    try:
        encoder=load_voice_encoder()
        audio,sr=librosa.load(io.BytesIO(audio_bytes),sr=16000)
        segments=librosa.effects.split(audio,top_db=30)
        identify_result={}
        for start ,end in segments:
            if (end-start)<sr*0.5:
                continue
            segment_audio=audio[start:end]
            wav=preprocess_wav(segment_audio)
            embedding =encoder.embed_utterance(wav)
            sid,score=identify_speaker(embedding,candiates_dict,threshold)
            if sid:
                if sid not in identify_result or score>identify_result[sid]:
                    identify_result[sid]=score
        return identify_result
    except Exception as e:
        st.error('bulk process error')
        return {}
    
       
    
    


