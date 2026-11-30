import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neural_network import MLPClassifier
import pickle

print("Loading data...")
data = pd.read_csv("intents.csv")

X = data['text']
y = data['intent']

print("Vectorizing text...")
# Convert text to numbers using TF-IDF for better word weight calculation
vectorizer = TfidfVectorizer()
X_vec = vectorizer.fit_transform(X)

print("Training Neural Network (this might take a few seconds)...")
# Train a Multi-Layer Perceptron (Neural Network) model
model = MLPClassifier(hidden_layer_sizes=(100,), max_iter=2000, random_state=42)
model.fit(X_vec, y)

print("Saving new brain...")
# Save model & vectorizer
with open("intent_model.pkl", "wb") as f:
    pickle.dump(model, f)
with open("vectorizer.pkl", "wb") as f:
    pickle.dump(vectorizer, f)

print("Neural Network Model trained successfully! You can now run Jarvis.")