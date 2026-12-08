"""Discord bot: /meeting /board /report /doubt /quiz /remind"""
from dotenv import load_dotenv
load_dotenv()
import os, asyncio, discord
from discord import app_commands
import agent

intents = discord.Intents.default()
bot = discord.Client(intents=intents)
tree = app_commands.CommandTree(bot)


class MeetingModal(discord.ui.Modal, title="Meeting notes"):
    notes = discord.ui.TextInput(label="Paste notes / transcript", style=discord.TextStyle.paragraph, max_length=4000)

    async def on_submit(self, i: discord.Interaction):
        await i.response.defer(thinking=True)
        cards = await asyncio.to_thread(agent.extract_and_add, str(self.notes))
        if not cards:
            return await i.followup.send("No action items found.")
        txt = "\n".join(f"• **{c['title']}** — {c['owner']} (due {c['deadline'] or 'n/a'})" for c in cards)
        await i.followup.send(f"Added {len(cards)} task(s) to the board:\n{txt}")


@tree.command(description="Extract tasks from meeting notes and add them to the Kanban board")
async def meeting(i: discord.Interaction):
    await i.response.send_modal(MeetingModal())


@tree.command(description="Show the current board")
async def board(i: discord.Interaction):
    cards = agent.board.list_cards()
    out = "\n".join(f"`{c['column']}` {c['title']} — {c['owner']}" for c in cards[:25]) or "Board is empty."
    await i.response.send_message(out)


@tree.command(description="Draft the weekly status report email")
async def report(i: discord.Interaction):
    await i.response.defer(thinking=True)
    r = await asyncio.to_thread(agent.weekly_report, os.getenv("REPORT_TO", ""))
    await i.followup.send(f"**Subject:** {r['subject']}\n```\n{r['body'][:1800]}\n```")


@tree.command(description="Ask a doubt")
async def doubt(i: discord.Interaction, question: str):
    await i.response.defer()
    await i.followup.send((await asyncio.to_thread(agent.ask, question))[:1900])


@tree.command(description="Get a quick quiz question")
async def quiz(i: discord.Interaction, topic: str):
    await i.response.defer()
    q = await asyncio.to_thread(agent.ask, f"Give one MCQ on {topic} with 4 options. Put the answer in a spoiler ||like this||.")
    await i.followup.send(q[:1900])


@tree.command(description="Set a reminder")
async def remind(i: discord.Interaction, minutes: app_commands.Range[int, 1, 1440], text: str):
    await i.response.send_message(f"Reminder set for {minutes} min.")
    await asyncio.sleep(minutes * 60)
    await i.channel.send(f"{i.user.mention} reminder: {text}")


@bot.event
async def on_ready():
    await tree.sync()
    print("Bot ready:", bot.user)


bot.run(os.environ["DISCORD_TOKEN"])
