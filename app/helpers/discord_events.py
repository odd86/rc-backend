import requests
from app.config import config
<<<<<<< Updated upstream
from app.schemas.proposal_schema import ProposalCreateRequest


def new_proposal(proposal: ProposalCreateRequest, proposal_in_db, organization):
    message = (f"\n\n----------------------------\n"
               f"**New Proposal Created**\n\n"
               f"**Author:** {proposal_in_db['proposer_username']}\n"
               f"**Organization:** {organization['name']}\n"
               f"**Proposal Number:** {proposal_in_db['proposal_number']}\n"
               f"**Proposal Type:** {proposal.proposal_type.value}\n"
               f"**Proposal End:** {proposal_in_db['end_time']}\n\n"
               f"----------------------------\n"
               f"**Title:** {proposal.title[:100]}\n"
               f"**Description:**\n{proposal.description[:1500]}\n\n"
               f"----------------------------\n"
               f"[View Proposal](https://neo-n3-governance-platform-frontend.pages.dev/proposals/{proposal_in_db['proposal_id']})")
    data = {
        "content": message,
        "embeds": None,
        "username": f"{proposal_in_db['proposer_username']} ({organization['name']})",
        "attachments": [],
        "flags": 4
    }
    config.send_neo_event(data)
=======
>>>>>>> Stashed changes


def new_proposal_message(message_in_db, proposal, organization):
    message = "\n\n----------------------------\n"
    message += "**New Proposal Message**\n\n"
    message += f"**Author:** {message_in_db['username']}\n"
    if organization:
        message += f"**Organization:** {organization['name']}\n\n"
    message += "----------------------------\n"
    message += f"**Proposal Title:** {proposal['title'][:100]}\n\n"
    message += f"**Proposal Description**:\n{proposal['description'][:300]}"
    if len(proposal['description']) > 300:
        message += f"... [Read More](https://neo-n3-governance-platform-frontend.pages.dev/proposals/{proposal['proposal_id']})\n"
    message += "\n----------------------------\n"
    message += f"**Message Content:**\n{message_in_db['content'][:1000]}\n\n"
    message += "----------------------------\n"
    message += f"[View Proposal](https://neo-n3-governance-platform-frontend.pages.dev/{proposal['proposal_id']})"
    author_username = message_in_db['username']
    if organization:
        author_username += f" ({organization['name']})"

    data = {
        "content": message,
        "embeds": None,
        "username": f"{author_username}",
        "attachments": [],
        "flags": 4
    }
    config.send_neo_event(data)


def new_proposal_council_vote(proposal, vote, organization):
    message = (f"**New Council Vote on Proposal**\n\n"
               f"**Proposal Title:** {proposal['title'][:100]}\n"
               f"**Proposal Number:** {proposal['proposal_number']}\n"
               f"**Organization:** {organization['name']}\n"
               f"**Vote:** {vote.value}\n\n"
               f"----------------------------\n"
               f"[View Proposal](https://governance.neo.org/proposals/proposals/{proposal['proposal_id']})")
    data = {
        "content": message,
        "embeds": None,
        "username": f"Council Vote ({organization['name']})",
        "attachments": [],
        "flags": 4
    }
    config.send_neo_event(data)