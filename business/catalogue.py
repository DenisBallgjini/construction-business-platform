from pathlib import Path

from PIL import Image, ImageOps

from .models import Project, db

captions = [
    "White landing with glass floor panel",
    "Island and timber flooring",
    "Oak vanity with black tap",
    "Brick wall beside tall windows",
    "Exposed brick beside stairs",
    "Pendant in a brick stairwell",
    "Sage cabinetry and pendant lights",
    "Brick shell with open ceiling",
    "Stone worktop with inset hob",
    "Rear elevation and courtyard",
    "Dark loft beneath a pitched roof",
    "Glazed panel on the landing",
    "Stripped fireplace and brick walls",
    "White stairs with dark balusters",
    "Open kitchen and dining space",
    "Outdoor pool lit at dusk",
    "Entrance hall and staircase",
    "Round mirror and walk-in shower",
    "Exposed timber framing",
    "Blue bedroom wall with bedside lighting",
    "Kitchen opening onto the garden",
    "Stairs and hallway console",
    "Glazed doors facing the lawn",
    "Garden elevation under scaffolding",
    "Bath and marble surround",
]
groups = [
    (
        "The sage kitchen",
        "Kitchens",
        "A compact island defines the cooking space. Pendant lights and a pale worktop soften the deep green cabinetry.",
        [15, 2, 7],
    ),
    (
        "Light on the landing",
        "Interiors",
        "Slim black balusters, pale stair treads and glazing bring daylight into the centre of the plan.",
        [14, 17, 1, 12, 22],
    ),
    (
        "Garden elevations",
        "Exteriors",
        "A collection of garden-facing elevations, from scaffolded walls to the meeting of terrace and lawn.",
        [10, 23, 24, 16],
    ),
    (
        "Stone & oak",
        "Bathrooms",
        "A study in bathroom finishes, with warm wood, simple fittings and light stone surfaces.",
        [25, 3, 18],
    ),
    (
        "Back to brick",
        "Restoration",
        "Exposed structure reveals the details usually hidden behind plaster, from masonry openings to timber framing.",
        [13, 19, 8, 5, 6],
    ),
    (
        "Beyond the island",
        "Kitchens",
        "Long work surfaces frame an open room with a view through to the garden.",
        [21, 9],
    ),
    (
        "Rooms in colour",
        "Interiors",
        "A selection of interior finishes pairing strong colour with quieter materials and natural light.",
        [11, 20, 4],
    ),
]


def seed():
    for title, category, summary, ids in groups:
        db.session.add(
            Project(
                title=title,
                category=category,
                location="London · illustrative",
                description=summary,
                photos=[{"file": f"{n}.webp", "alt": captions[n - 1]} for n in ids],
            )
        )
    db.session.commit()


def resize(image, folder, name):
    image = ImageOps.exif_transpose(image).convert("RGB")
    image.info.clear()
    for prefix, width in [("", 1600), ("small-", 640)]:
        copy = image.copy()
        copy.thumbnail((width, width), Image.Resampling.LANCZOS)
        copy.save(Path(folder) / (prefix + name), "WEBP", quality=84)
