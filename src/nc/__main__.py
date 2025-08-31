import json
import os
import zipfile

import click

BASE_QUILLPAD = {
  "version": 43,
  "notes": []
}

def convert_contents(contents: list) -> str:
    result = ""

    for section in contents:
        if section["format"] == "HEADING":
            pass # don't put heading in the content
        elif section["format"] == "BOLD":
            result += f"**{section['text']}**"
        elif section["format"] == "ITALIC":
            result += f"*{section['text']}*"
        elif section["format"] == "STRIKETHROUGH":
            result += f"~~{section['text']}~~"
        elif section["format"] == "UNDERLINE":
            result += f"__{section['text']}__"
        elif section["format"] == "CHECKLIST_UNCHECKED":
            result += f"- [ ] {section['text']}\n"
        elif section["format"] == "CHECKLIST_CHECKED":
            result += f"- [x] {section['text']}\n"
        else:
            result += section["text"]

    return result

def convert_checklist_item(item: dict) -> dict:
    checklist_item = {}

    checklist_item["content"] = item["text"]

    checklist_item["isDone"] = item["format"] == "CHECKLIST_CHECKED"

    return checklist_item

def add_ids_to_list(items: list) -> list:
    for item in range(len(items)):
        items[item]["id"] = item + 1
    return items


def convert_note(note: str) -> str:
    content = json.loads(note["description"])["note"]

    headers = [ section["text"] for section in content if section["format"] == "HEADING" ]

    is_list = any([ section["text"] for section in content if section["format"].startswith("CHECKLIST") ])

    if is_list:
        new_note = {
            "isList": True,
            "taskList": [ convert_checklist_item(section) for section in content if section["format"].startswith("CHECKLIST") ],
        }
        new_note["taskList"] = add_ids_to_list(new_note["taskList"])
        new_note["title"] = headers[0] if headers else "Unkown List"
    else:
        new_note = {}
        new_note_content = convert_contents(content)
        new_note["content"] = new_note_content
        new_note["title"] = headers[0] if headers else new_note_content.replace("\n", "")[:30]

    new_note["isArchived"] = note["state"] == "ARCHIVED"

    new_note["creationDate"] = note["timestamp"] // 1000
    new_note["modifiedDate"] = note["updateTimestamp"] // 1000

    return new_note

@click.command()
@click.argument("source_file_path", type=click.File('rb'))
@click.argument("destination_file_path", type=str)
def convert(source_file_path, destination_file_path):
    src = json.load(source_file_path)

    quillpad_output_notes = [
        convert_note(note) for note in src["notes"]
    ]

    quillpad_output_notes = add_ids_to_list(quillpad_output_notes)

    quillpad_output = BASE_QUILLPAD.copy()
    quillpad_output["notes"] = quillpad_output_notes

    absolute_destination_file_path = os.path.expanduser(destination_file_path)

    with zipfile.ZipFile(absolute_destination_file_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("backup.json", json.dumps(quillpad_output))

if __name__ == '__main__':
    convert()
