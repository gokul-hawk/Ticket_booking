import tkinter as tk
from tkinter import scrolledtext
from dotenv import load_dotenv
import agent
import db

load_dotenv()
db.initialize_db()

class SeatBookingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Theater Seat Booking Agent")
        self.root.geometry("600x500")
        
        self.chat_display = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, state='disabled', font=("Helvetica", 10))
        self.chat_display.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        self.input_frame = tk.Frame(self.root)
        self.input_frame.pack(padx=10, pady=(0, 10), fill=tk.X)
        
        self.user_input = tk.Entry(self.input_frame, font=("Helvetica", 12))
        self.user_input.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.user_input.bind("<Return>", self.send_message)
        
        self.send_button = tk.Button(self.input_frame, text="Send", command=self.send_message, font=("Helvetica", 10))
        self.send_button.pack(side=tk.RIGHT)
        
        self.state_messages = []
        
        self.display_message("Agent: Hello! I can help you book theater seats. What movie would you like to watch?")

    def display_message(self, message):
        self.chat_display.config(state='normal')
        self.chat_display.insert(tk.END, message + "\n\n")
        self.chat_display.see(tk.END)
        self.chat_display.config(state='disabled')

    def send_message(self, event=None):
        user_text = self.user_input.get().strip()
        if not user_text:
            return
            
        self.user_input.delete(0, tk.END)
        self.display_message(f"You: {user_text}")
        
        try:
            response, self.state_messages = agent.process_message(user_text, self.state_messages)
            self.display_message(f"Agent: {response}")
        except Exception as e:
            self.display_message(f"System Error: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SeatBookingApp(root)
    root.mainloop()
