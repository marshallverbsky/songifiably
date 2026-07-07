#!/usr/bin/python3
#-*- encoding: Utf-8 -*-
from numpy import array as nparray, sin, pi, arange, concatenate
from os.path import dirname, realpath
from pathlib import Path
from argparse import ArgumentParser
from pydub import AudioSegment
from pydub.silence import split_on_silence
from sys import stderr
from json import dumps
import json

UTILS_DIR = realpath(dirname(__file__))

ROOT_DIR = realpath(UTILS_DIR + '/..')
FINGERPRINTING_DIR = realpath(ROOT_DIR + '/fingerprinting')

import sys
sys.path.append(FINGERPRINTING_DIR)

from communication import recognize_song_from_signature
from algorithm import SignatureGenerator

"""
    Sample usage: ./songifiably.py ../audio.wav
"""


if __name__ == '__main__':

    args = ArgumentParser(description = 'Generate a Shazam fingerprint from a ' +
        "sound file, perform song recognition towards Shazam's servers and " +
        'print obtained information to the standard output.')
    
    args.add_argument('input_file', help = 'The .WAV or .MP3 file to recognize.')
    
    args = args.parse_args()
    
    audio = AudioSegment.from_file(args.input_file)

chunks = split_on_silence (
    audio, 
    min_silence_len = 250,
    silence_thresh = -90,
    keep_silence = True,
    seek_step = 100
)

for i, chunk in enumerate(chunks):
    
    chunkrec = chunk.set_sample_width(2).set_frame_rate(16000).set_channels(1)
    
    signature_generator = SignatureGenerator()
    signature_generator.feed_input(chunkrec.get_array_of_samples())
    
    signature_generator.MAX_TIME_SECONDS = 12
    if chunk.duration_seconds > 12 * 3:
        signature_generator.samples_processed += 16000 * (int(chunk.duration_seconds / 2) - 6)
    
    results = '(Not enough data)'
    
    while True:
        
        signature = signature_generator.get_next_signature()
        
        if not signature:
            print(dumps(results, indent = 4, ensure_ascii = False))
            break
        
        results = recognize_song_from_signature(signature)
        
        if results['matches']:
            song = (results['track']['title'])
            print(song)
            artist = (results['track']['subtitle'])
            print(artist)
            try:
                album = (results['track']['sections'][0]['metadata'][0]['text'])
                print(album)
                break
            except IndexError:
                album = "Unknown"
                print("ALBUM NOT FOUND")
                break

        else:
            
            stderr.write(('[ Note: No matching songs for the first %g seconds, ' +
                'trying to recognize more input... ]\n') % (signature_generator.samples_processed / 16000))
            stderr.flush()


    savepath = Path(f"/home/mverbsky/media/music/{artist}/{album}/{song}.mp3")
    savepath.parent.mkdir(parents=True, exist_ok=True)

    print(f"Exporting chunk{i}.mp3 as {song} from {album} by {artist}")
    chunk.export(
        savepath,
        format = "mp3",
        parameters = ["-q:a", "0"]
    )

