#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jan  1 15:22:23 2026

@author: dylanjr

Description:
    Generates TTS audio files for Anki flashcards using [Kokoro TTS](https://github.com/hexgrad/kokoro).

Language Note:
    This script is specifically tailored for American English (En-us).
    The IPA mapping and stress handling are designed exclusively for English
    phonology. Using this script for other languages will likely require
    modifying the IPA mapping and regex patterns accordingly.

Requirements:
    - kokoro
    - pydub
    - soundfile (as sf)
    - ffmpeg (installed via Homebrew for Apple Silicon)

Usage:
    1. Ensure the required libraries are installed.
    2. Set the ANKI_MEDIA_DIR to your Anki media folder path.
    3. Run the script with desired words and optional IPA pronunciations.
    4. The generated MP3 files will be saved directly into the Anki media folder.

Example:
    anki_tts('rancor', ipa='/ˈɹæŋkəɹ/')

Available voice options installed:
    - af_bella
    - af_heart
"""

import os
import re
import io
import warnings

import soundfile as sf
from kokoro import KPipeline
from pydub import AudioSegment

# --- Configuration ---

VOICE_MODEL = 'af_heart'
VOICE_SPEED = 1
LANG_CODE = 'a'

ANKI_MEDIA_DIR = os.path.expanduser(
    '~/Library/Application Support/Anki2/Dylan/collection.media'
)

# External Tools (Apple Silicon / Homebrew specific paths)
os.environ['PHONEMIZER_ESPEAK_LIBRARY'] = '/opt/homebrew/lib/libespeak-ng.dylib'
os.environ['PHONEMIZER_ESPEAK_PATH'] = '/opt/homebrew/bin/espeak-ng'
AudioSegment.converter = '/opt/homebrew/bin/ffmpeg'

# Mute warnings for a clean background run
warnings.filterwarnings('ignore')


# --- Constants & Mappings ---

MISAKI_CONSONANTS = "bdfhjklmnpstvwzɡŋɹʃʒðθʤʧɾ"

# IPA to Misaki Mapping
# Order matters: Longest strings first to avoid greedy matching
IPA_TO_MISAKI_MAP = {

# I don't actually need to map every symbol, only those that differ from standard IPA

    # Special characters
    '(ə)': 'ᵊ',

    # Diphthongs
    'eɪ': 'A',
    'aɪ': 'I',
    'aʊ': 'W',
    'ɔɪ': 'Y',
    'oʊ': 'O',
    'əʊ': 'Q',

    # Consonant Clusters
    'dʒ': 'ʤ',
    'tʃ': 'ʧ',

    # Vowels & Special Symbols
    'æ': 'æ',
    'ɑ': 'ɑ',
    'ɔ': 'ɔ',
    'ɛ': 'ɛ',
    'ɜ': 'ɜ',
    'ɪ': 'ɪ',
    'ʊ': 'ʊ',
    'ʌ': 'ʌ',
    'ə': 'ə',
    'i': 'i',
    'u': 'u',
    

    # R-colored vowels
    'ɝ': 'ɜɹ',
    'ɚ': 'əɹ',

    # Consonants
    'ɡ': 'ɡ',
    'g': 'ɡ',  # Common user input 'g'
    'ŋ': 'ŋ',
    'ɹ': 'ɹ',
    'r': 'ɹ',  # Common user input 'r'
    'ʃ': 'ʃ',
    'ʒ': 'ʒ',
    'ð': 'ð',
    'θ': 'θ',
    'ɾ': 'ɾ',
}

# Pre-sort keys by length descending
SORTED_MAPPING_KEYS = sorted(IPA_TO_MISAKI_MAP.keys(), key=len, reverse=True)


# --- Functions ---

def to_misaki(ipa_text):
    """
    Converts standard English IPA symbols into Kokoro's 
    specific 49-token 'Misaki' dialect.

    Args:
        ipa_text (str): The IPA pronunciation string.
    
    Returns:
        str: The converted Misaki dialect string.
    """
    # 1. Remove ties
    clean_ipa = (
        ipa_text
        .replace('\u0361', '')
        .replace('\u035c', '')
        .replace('\u2040', '')
        .replace('\u203F', '')
        .replace('\u02D0', '')
    )

    # 2. Apply IPA to Misaki mapping
    result = clean_ipa
    for key in SORTED_MAPPING_KEYS:
        result = result.replace(key, IPA_TO_MISAKI_MAP[key])

    # 3. Reorder stress markings
    # Reorder stress markings to be after consonants and before vowels.
    pattern = f'([ˈˌ])([{MISAKI_CONSONANTS}]+)'
    result = re.sub(pattern, r'\2\1', result)

    return result.strip()

def anki_tts(word, ipa=None):
    """
    Processes a word through Kokoro and exports directly to MP3 in Anki media folder.
    1. If IPA is provided, converts it to Misaki dialect.
    2. Generates TTS audio using Kokoro.
    3. Saves the output as "En-us-word.mp3" in Anki media folder.

    Args:
        word (str): The target word.
        ipa (str, optional): The IPA pronunciation of the word.

    Returns:
        None
    """
    if not os.path.exists(ANKI_MEDIA_DIR):
        print(f'Error: Anki media folder not found at {ANKI_MEDIA_DIR}')
        return

    # Prepare pronunciation
    if ipa:
        misaki_phonemes = to_misaki(ipa)
        print(f'Generating from IPA: {ipa} -> {misaki_phonemes}')
        pronunciation = f'[{word}]({misaki_phonemes})'
        print(f'{pronunciation}')
    else:
        pronunciation = word
        print(f'Generating with standard text: {pronunciation}')

    # Initialize Kokoro pipeline
    pipeline = KPipeline(lang_code=LANG_CODE, repo_id='hexgrad/Kokoro-82M')
    generator = pipeline(pronunciation, voice=VOICE_MODEL, speed=VOICE_SPEED)

    for i, (gs, ps, audio) in enumerate(generator):
        print(i)
        print(gs)
        print(ps)

        # Use RAM (BytesIO) instead of a physical temp file
        buffer = io.BytesIO()

        # Write the raw audio array into the buffer as a WAV format
        sf.write(buffer, audio, 24000, format='WAV')
        buffer.seek(0)

        # Convert to MP3
        audio_seg = AudioSegment.from_wav(buffer)
        filename = f'En-us-{word}.mp3'
        file_path_mp3 = os.path.join(ANKI_MEDIA_DIR, filename)

        # Export the file
        audio_seg.export(file_path_mp3, format='mp3', bitrate='192k')
        print(f'Successfully created: {file_path_mp3}')
