
from ballot_classifier import BallotClassifier

classifier = BallotClassifier()

image_path = "dataset/images/07_party_a_cross.png"

result = classifier.classify_ballot(image_path)

print("\n===== BALLOTVISION AI RESULT =====")

print("Status:", result["status"])
print("Selected candidate:", result["selected_candidate"])
print("Selected party:", result["selected_party"])

print("\nVoting Box Analysis:")

for box in result["boxes"]:
    print(
        f'{box["candidate"]}: '
        f'{box["label"]} '
        f'({box["confidence"]:.2f}%)'
    )
