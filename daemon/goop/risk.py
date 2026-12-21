"""Plain words for approval cards: what an action means, and a warning when it can do harm. A card is read by people who do not
program. The warning list catches common dangers; it cannot catch every one, so no command is ever described as safe here."""
import re

_RISKS = [
    (r"\b(sudo|doas|pkexec|su)\b", "It uses the administrator password, so it can change anything on this computer."),
    (r"\b(rm|rmdir|shred|unlink|truncate)\b|\s-delete\b", "It deletes things. Deleted files usually cannot be brought back."),
    (r"\b(dd|mkfs(\.\w+)?|fdisk|parted|wipefs)\b", "It can erase a whole disk."),
    (r"\b(curl|wget)\b.*\|\s*(ba|z|fi)?sh\b|\b(curl|wget)\b.*\|\s*(python3?|perl)\b", "It downloads something from the internet and runs it straight away."),
    (r"\b(curl|wget|scp|rsync|ssh|nc)\b", "It sends or fetches things over the internet."),
    (r"\b(pacman|yay|paru|pip3?|npm|npx|cargo)\b", "It installs or removes software."),
    (r"\b(chmod|chown)\b", "It changes who is allowed to use files."),
    (r"\b(shutdown|reboot|poweroff|kill|pkill|killall|systemctl)\b", "It can close programs or turn the computer off."),
    (r"\bgit\b.*\b(reset|clean|restore|checkout|rm)\b", "It can throw away work in this project."),
    (r"\bgit\b.*\bpush\b", "It sends your work over the internet and can replace what is there."),
    (r"\bcrontab\b", "It changes what the computer runs by itself."),
    (r"(^|[;&|]\s*)((bash|sh|zsh|fish|source|python3?|perl|ruby|node)\s+\S|\.\s+\S|\.{0,2}/\S)",
     "It runs a program or script, which can do anything you can do."),
    (r"(&>|(?<![>&])>)(?![>&])(?!\s*/dev/null)|\b(mv|cp)\b", "It can replace files that are already there."),
]

MEANING = {
    "type": "Goop wants to type a command for you. Commands can change or delete things on this computer.",
    "move": "Goop wants to move or rename the files listed below.",
    "undo": "Goop wants to put the files it moved last time back where they were.",
    "screenshot": "Goop wants to take a picture of this window and send it to the AI.",
    "read_page": "Goop wants to send the words on this web page to the AI.",
    "read": "Goop wants to send what is inside this file to the AI.",
    "context": "Goop wants to send what is in this window to the AI, along with your question.",
    "list": "Goop wants to send the names of the files in a folder to the AI.",
    "lesson": "Goop wants to build a 3D lesson. This uses your AI plan and can cost money.",
}


def meaning(kind):
    return MEANING.get(kind, "Goop wants to do something and needs your OK.")


def warning(command):
    """Why a typed command could do harm ("" when nothing on the list matches)."""
    found = [text for pattern, text in _RISKS if re.search(pattern, command)]
    return " ".join(found[:2])
