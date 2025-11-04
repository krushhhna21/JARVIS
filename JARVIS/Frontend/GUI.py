from PyQt5.QtWidgets import QApplication, QMainWindow, QTextEdit, QStackedWidget, QWidget, QLineEdit, QGridLayout, QVBoxLayout, QHBoxLayout, QPushButton, QFrame, QLabel, QSizePolicy
from PyQt5.QtGui import QIcon, QPainter, QMovie, QColor, QTextCharFormat, QFont, QPixmap, QTextBlockFormat
from PyQt5.QtCore import Qt, QSize, QTimer
from dotenv import dotenv_values
import sys
import os
import traceback
import subprocess

env_vars = dotenv_values(".env")
Assistantname = env_vars.get("Assistantname")
current_dir = os.getcwd()
old_chat_message = ""
TempDirPath = rf"{current_dir}\Frontend\Files"
GraphicsDirPath = rf"{current_dir}\Frontend\Graphics"

def TempDictonaryPath(Filename):
    Path = rf"{TempDirPath}\{Filename}"
    return Path

def AnswerModifier(Answer):
    lines = Answer.split("\n")
    non_empty_lines = [line for line in lines if line.strip()]
    modified_answer = "\n".join(non_empty_lines)
    return modified_answer

def QueryModifier(Query):
    new_query = Query.lower().strip()
    query_words = new_query.split()

    # Guard: if the query is empty, return an empty string (caller should handle it).
    if not query_words:
        return ""
    question_words = ["how", "what", "when", "where", "who", "which", "why", "can you", "whom", "whose", "what's", "where's"]

    if any(word + " " in new_query for word in question_words):
        if query_words[-1][-1] in [".", "?", "!"]:
            new_query = new_query[:-1] + "?"
        else:
            new_query += "?"
    
    else:
        if query_words[-1][-1] in [".", "?", "!"]:
            new_query = new_query[:-1] + "."
        else:
            new_query += "."

    return new_query.capitalize()

def SetMicrophoneStatus(Command):
    with open(rf"{TempDirPath}\Mic.data", "w", encoding="utf-8") as file:
        file.write(Command)

def GetMicrophoneStatus():
    with open(rf"{TempDirPath}\Mic.data", "r", encoding="utf-8") as file:
        Status = file.read()
    return Status

def SetAssistantStatus(Status):
    with open (rf"{TempDirPath}\Status.data", "w", encoding="utf-8") as file:
        file.write(Status)

def GetAssistantStatus():
    with open (rf"{TempDirPath}\Status.data", "r", encoding="utf-8") as file:
        Status = file.read()
    return Status

def MicButtonInitialed():
    SetMicrophoneStatus("False")

def MicButtonClosed():
    SetMicrophoneStatus("True")

def GraphicsDictonaryPath(Filename):
    Path = rf"{GraphicsDirPath}\{Filename}"
    return Path

def TempDirectoryPath(Filename):
    Path = rf"{TempDirPath}\{Filename}"
    return Path

def ShowTextToScreen(Text):
    with open(rf"{TempDirPath}\Responses.data", "w", encoding="utf-8") as file:
        file.write(Text)

class ChatSection(QWidget):

    def __init__(self):
        super(ChatSection, self).__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(-10, 40, 40, 100)
        layout.setSpacing(-100)
        self.chat_text_edit = QTextEdit()
        self.chat_text_edit.setReadOnly(True)
        self.chat_text_edit.setTextInteractionFlags(Qt.NoTextInteraction)   # No text interaction
        self.chat_text_edit.setFrameStyle(QFrame.NoFrame)
        layout.addWidget(self.chat_text_edit)
        self.setStyleSheet("background-color: black;")
        layout.setSizeConstraint(QVBoxLayout.SetDefaultConstraint)
        layout.setStretch(1, 1)
        self.setSizePolicy(QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding))
        text_color = QColor(Qt.blue)
        text_color_text = QTextCharFormat()
        text_color_text.setForeground(text_color)
        self.chat_text_edit.setCurrentCharFormat(text_color_text)
        self.gif_label = QLabel()
        self.gif_label.setStyleSheet("border: none;")
        movie = QMovie(GraphicsDictonaryPath("Jarvis.gif"))
        max_gif_size_W = 480
        max_gif_size_H = 270
        movie.setScaledSize(QSize(max_gif_size_W, max_gif_size_H))
        self.gif_label.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        self.gif_label.setMovie(movie)
        movie.start()
        layout.addWidget(self.gif_label)
        self.label = QLabel("")
        self.label.setStyleSheet("color: white; font-size: 16px; margin-right: 195px; border: none; margin-top: -30px;")
        self.label.setAlignment(Qt.AlignRight)
        layout.addWidget(self.label)
        # Button to quickly open the .env file (hidden by default)
        self.env_button = QPushButton("Edit .env / .env.example")
        self.env_button.setStyleSheet("background-color: rgba(255,255,255,0.06); color: white; padding: 6px 10px; border: 1px solid #444;")
        self.env_button.clicked.connect(self.open_env_file)
        self.env_button.hide()
        layout.addWidget(self.env_button, alignment=Qt.AlignRight)
        layout.setSpacing(-10)
        layout.addWidget(self.gif_label)
        # Action confirmation widget (hidden by default)
        self.action_widget = QWidget()
        self.action_widget.setStyleSheet("background-color: #111; border: 1px solid #333; padding: 6px;")
        action_layout = QHBoxLayout(self.action_widget)
        action_layout.setContentsMargins(6, 2, 6, 2)
        self.action_label = QLabel("")
        self.action_label.setStyleSheet("color: white;")
        self.allow_button = QPushButton("Allow")
        self.deny_button = QPushButton("Deny")
        self.allow_button.setFixedSize(80, 28)
        self.deny_button.setFixedSize(80, 28)
        self.allow_button.clicked.connect(self._allow_action)
        self.deny_button.clicked.connect(self._deny_action)
        action_layout.addWidget(self.action_label)
        action_layout.addStretch(1)
        action_layout.addWidget(self.deny_button)
        action_layout.addWidget(self.allow_button)
        self.action_widget.hide()
        layout.addWidget(self.action_widget)
        font = QFont()
        font.setPointSize(13)
        self.chat_text_edit.setFont(font)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.loadMessages)
        self.timer.timeout.connect(self.SpeechRecogText)
        self.timer.start(5)
        self.chat_text_edit.viewport().installEventFilter(self)
        self.setStyleSheet("""
                QScrollBar:vertical {
                    border: none;
                    background: black;
                    width: 10px;
                    margin: 0px 0px 0px 0px;
                }
                
                QScrollBar::handle:vertical {
                    background: white;
                    min-height: 20px;
                }
                
                QScrollBar::add-line:vertical {
                    background: black;
                    subcontrol-position: bottom;
                    subcontrol-origin: margin;
                    height: 10px;
                }
                
                QScrollBar::sub-line:vertical {
                    background: black;
                    subcontrol-position: top;
                    subcontrol-origin: margin;
                    height: 10px;
                }
                
                QScrollBar::up-arrow:vertical, QScrollBar::down-arrow:vertical {
                    border: none;
                    background: none;
                    color: none;
                }
                
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                    background: none;
                }
            """)

    def loadMessages(self):
        
        global old_chat_message

        with open(TempDirectoryPath("Responses.data"), "r", encoding="utf-8") as file:
            messages = file.read()

            if None == messages:
                pass

            elif len(messages) <= 1:
                pass

            elif str(old_chat_message)==str(messages):
                pass

            else:
                # Detect Groq/model errors and surface clearer guidance to the user
                try:
                    msg_lower = messages.lower()
                except Exception:
                    msg_lower = ""

                # Simple heuristics to detect a model-not-found / Groq model error
                is_model_error = False
                for indicator in ["model_not_found", "model not found", "the model `", "groq model error", "does not exist or you do not have access"]:
                    if indicator in msg_lower:
                        is_model_error = True
                        break

                if is_model_error:
                    # Present the original error in red and add a short actionable suggestion
                    help_text = (
                        "[GROQ MODEL ERROR] The assistant detected a Groq model access error.\n"
                        + messages
                        + "\n\nSuggested actions:\n"
                        + " - Open and edit the project's .env file and set GROQ_MODEL to a model name your Groq key can access.\n"
                        + f" - The project root path: {current_dir}\\.env\n"
                        + " - If you don't have a usable model, set USE_API=False to fall back to the offline stub mode.\n"
                        + "\nClick 'Edit .env / .env.example' to open the file now."
                    )
                    self.addMessage(message=help_text, color="red")
                    # show the env button so the user can quickly edit the file
                    self.env_button.show()

                # Check for pending action file
                try:
                    action_path = TempDirectoryPath('Actions.data')
                    if os.path.exists(action_path):
                        with open(action_path, 'r', encoding='utf-8') as af:
                            action_raw = af.read()
                        # show a simple action summary and buttons
                        self.action_label.setText('Pending action: ' + action_raw)
                        self.action_widget.show()
                    else:
                        self.action_label.setText('')
                        self.action_widget.hide()
                except Exception:
                    pass

                else:
                    self.addMessage(message=messages, color="White")
                    # hide env button for normal messages
                    self.env_button.hide()

                old_chat_message = messages

    def SpeechRecogText(self):
        with open(TempDirectoryPath("Status.data"), "r", encoding="utf-8") as file:
            messages = file.read()
            self.label.setText(messages)

    def load_icon(self, path, width=60, height=60):
        pixmap = QPixmap(path)
        new_pixmap = pixmap.scaled(width, height)
        self.icon_label.setPixmap(new_pixmap)

    def toggle_icon(self, event=None):

        if self.toggled:
            self.load_icon(GraphicsDictonaryPath("voice.png"), 60, 60)
            MicButtonInitialed()
        
        else:
            self.load_icon(GraphicsDictonaryPath("mic.png"), 60, 60)
            MicButtonClosed()

        self.toggled = not self.toggled

    def addMessage(self, message, color):
        cursor = self.chat_text_edit.textCursor()
        format = QTextCharFormat()
        formatm = QTextBlockFormat()
        formatm.setTopMargin(10)
        formatm.setLeftMargin(10)
        format.setForeground(QColor(color))
        cursor.setCharFormat(format)
        cursor.setBlockFormat(formatm)
        cursor.insertText(message + "\n")
        self.chat_text_edit.setTextCursor(cursor)

    def _allow_action(self):
        """Execute the pending action by running the runner script and display result."""
        try:
            # log the allow click
            try:
                with open(rf"{current_dir}\Data\actions.log", 'a', encoding='utf-8') as lf:
                    import datetime as _dt
                    lf.write(f"[{_dt.datetime.now().isoformat()}] GUI: Allow clicked\n")
            except Exception:
                pass
            python_exe = os.path.join(current_dir, '.venv', 'Scripts', 'python.exe')
            runner = os.path.join(current_dir, 'run_pending_action.py')
            # run runner synchronously and wait
            proc = subprocess.run([python_exe, runner], capture_output=True, text=True, timeout=30)
            # read result file
            res_path = TempDirectoryPath('ActionsResult.data')
            if os.path.exists(res_path):
                with open(res_path, 'r', encoding='utf-8') as f:
                    import json
                    data = json.loads(f.read())
                    success = data.get('success')
                    msg = data.get('message')
                    color = 'white' if success else 'red'
                    self.addMessage(f"[ACTION RESULT] {msg}", color)
            else:
                # fall back to process output
                out = proc.stdout.strip() if proc.stdout else proc.stderr.strip()
                self.addMessage(f"[ACTION RESULT] {out}", 'white')

        except Exception as e:
            self.addMessage(f"[ACTION EXEC ERROR] {e}", 'red')
        finally:
            # hide buttons
            try:
                self.action_label.setText('')
                self.action_widget.hide()
            except Exception:
                pass
            self.allow_button.hide()
            self.deny_button.hide()

    def _deny_action(self):
        """Cancel the pending action and write a small result noting denial."""
        try:
            # log the deny click
            try:
                with open(rf"{current_dir}\Data\actions.log", 'a', encoding='utf-8') as lf:
                    import datetime as _dt
                    lf.write(f"[{_dt.datetime.now().isoformat()}] GUI: Deny clicked\n")
            except Exception:
                pass
            path = TempDirectoryPath('Actions.data')
            if os.path.exists(path):
                os.remove(path)
            # write a result file so other parts can see
            res_path = TempDirectoryPath('ActionsResult.data')
            with open(res_path, 'w', encoding='utf-8') as f:
                f.write('{"success": false, "message": "Action denied by user"}')
            self.addMessage('[ACTION] Denied by user', 'white')
        except Exception as e:
            self.addMessage(f"[ACTION CANCEL ERROR] {e}", 'red')
        finally:
            try:
                self.action_label.setText('')
                self.action_widget.hide()
            except Exception:
                pass
            self.allow_button.hide()
            self.deny_button.hide()

    def open_env_file(self):
        """Open the workspace .env (or .env.example) in the user's default editor (Windows-friendly)."""
        try:
            env_path = os.path.join(current_dir, ".env")
            example_path = os.path.join(current_dir, ".env.example")
            if os.path.exists(env_path):
                # Windows: os.startfile will open the file in the default editor
                try:
                    os.startfile(env_path)
                    return
                except Exception:
                    pass

            if os.path.exists(example_path):
                try:
                    os.startfile(example_path)
                    return
                except Exception:
                    pass

            # Fallback: show a message in the chat area if no env file is found or cannot be opened
            fallback_msg = (
                "Could not open .env or .env.example automatically.\n"
                + f"Please edit or create a .env in the project root: {current_dir}\\.env\n"
                + "Ensure GROQ_MODEL and GroqAPIKey are set, and set USE_API=False to use offline mode."
            )
            self.addMessage(fallback_msg, "red")
        except Exception:
            # If anything goes wrong, append the traceback to the chat for debugging
            tb = traceback.format_exc()
            self.addMessage("Error opening env file:\n" + tb, "red")

class InitialScreen(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        gif_label = QLabel()
        movie = QMovie(GraphicsDictonaryPath("Jarvis.gif"))
        gif_label.setMovie(movie)
        max_gif_size_H = int(screen_width / 16 * 9)
        movie.setScaledSize(QSize(screen_width, max_gif_size_H))
        gif_label.setAlignment(Qt.AlignCenter)
        movie.start()
        gif_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.icon_label = QLabel()
        pixmap = QPixmap(GraphicsDictonaryPath("Mic_on.png"))
        new_pixmap = pixmap.scaled(60, 60)
        self.icon_label.setPixmap(new_pixmap)
        self.icon_label.setFixedSize(150, 150)
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.toggled = True
        self.toggle_icon()
        self.icon_label.mousePressEvent = self.toggle_icon
        self.label = QLabel("")
        self.label.setStyleSheet("color: white; font-size: 16px; margin-bottom: 0;")
        content_layout.addWidget(gif_label, alignment=Qt.AlignCenter)
        content_layout.addWidget(self.label, alignment=Qt.AlignCenter)
        content_layout.addWidget(self.icon_label, alignment=Qt.AlignCenter)
        content_layout.setContentsMargins(0, 0, 0, 150)
        self.setLayout(content_layout)
        self.setFixedHeight(screen_height)
        self.setFixedWidth(screen_width)
        self.setStyleSheet("background-color: black;")
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.SpeechRecogText)
        self.timer.start(5)

    def SpeechRecogText(self):
        with open(TempDirectoryPath("Status.data"), "r", encoding="utf-8") as file:
            messages = file.read()
            self.label.setText(messages)

    def load_icon(self, path, width=60, height=60):
        pixmap = QPixmap(path)
        new_pixmap = pixmap.scaled(width, height)
        self.icon_label.setPixmap(new_pixmap)

    def toggle_icon(self, event=None):
        
        if self.toggled:
            self.load_icon(GraphicsDictonaryPath("Mic_on.png"), 60, 60)
            MicButtonInitialed()
        
        else:
            self.load_icon(GraphicsDictonaryPath("Mic_off.png"), 60, 60)
            MicButtonClosed()

        self.toggled = not self.toggled

class MessageScreen(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()
        layout = QVBoxLayout()
        label = QLabel("")
        layout.addWidget(label)
        chat_section = ChatSection()
        layout.addWidget(chat_section)
        self.setLayout(layout)
        self.setStyleSheet("background-color: black;")
        self.setFixedHeight(screen_height)
        self.setFixedWidth(screen_width)

class CustomTopBar(QWidget):

    def __init__(self, parent, stack_widget):
        super().__init__(parent)
        self.initUI()
        self.current_screen = None
        self.stack_widget = stack_widget

    def initUI(self):
        self.setFixedHeight(50)
        layout = QHBoxLayout(self)
        layout.setAlignment(Qt.AlignRight)
        home_button = QPushButton()
        home_icon = QIcon(GraphicsDictonaryPath("Home.png"))
        home_button.setIcon(home_icon)
        home_button.setText("  Home")
        home_button.setStyleSheet("height:40px; line-height:40px ; background-color:white ; color: black")
        message_button = QPushButton()
        message_icon = QIcon(GraphicsDictonaryPath("Chats.png"))
        message_button.setIcon(message_icon)
        message_button.setText("  Chat")
        message_button.setStyleSheet("height:40px; line-height:40px; background-color:white ; color: black")
        minimize_button = QPushButton()
        minimize_icon = QIcon(GraphicsDictonaryPath("Minimize2.png"))
        minimize_button.setIcon(minimize_icon)
        minimize_button.setStyleSheet("background-color:white")
        minimize_button.clicked.connect(self.minimizeWindow)
        self.maximize_button = QPushButton()
        self.maximize_icon = QIcon(GraphicsDictonaryPath("Maximize.png"))
        self.restore_icon = QIcon(GraphicsDictonaryPath("Minimize.png"))
        self.maximize_button.setIcon(self.maximize_icon)
        self.maximize_button.setFlat(True)
        self.maximize_button.setStyleSheet("background-color:white")
        self.maximize_button.clicked.connect(self.maximizeWindow)
        close_button = QPushButton()
        close_icon = QIcon(GraphicsDictonaryPath("Close.png"))
        close_button.setIcon(close_icon)
        close_button.setStyleSheet("background-color:white")
        close_button.clicked.connect(self.close_window)
        line_frame = QFrame()
        line_frame.setFixedHeight(1)
        line_frame.setFrameShape(QFrame.HLine)
        line_frame.setFrameShadow(QFrame.Sunken)
        line_frame.setStyleSheet("border-color: black;")
        title_label = QLabel(f" {str(Assistantname).capitalize()}  AI  ")
        title_label.setStyleSheet("color: black; font-size: 18px;; background-color: white")
        home_button.clicked.connect(lambda: self.stack_widget.setCurrentIndex(0))
        message_button.clicked.connect(lambda: self.stack_widget.setCurrentIndex(1))
        layout.addWidget(title_label)
        layout.addStretch(1)
        layout.addWidget(home_button)
        layout.addWidget(message_button)
        layout.addStretch(1)
        layout.addWidget(minimize_button)
        layout.addWidget(self.maximize_button)
        layout.addWidget(close_button)
        layout.addWidget(line_frame)
        self.draggable = True
        self.offset = None
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.white)
        super().paintEvent(event)

    def minimizeWindow(self):
        self.parent().showMinimized()

    def maximizeWindow(self):
        if self.parent().isMaximized():
            self.parent().showNormal()
            self.maximize_button.setIcon(self.maximize_icon)
        else:
            self.parent().showMaximized()
            self.maximize_button.setIcon(self.restore_icon)

    def close_window(self):
        self.parent().close()

    def mousePressEvent(self, event):
        if self.draggable:
            self.offset = event.pos()

    def mouseMoveEvent(self, event):
        if self.draggable and self.offset:
            new_pos = event.globalPos() - self.offset
            self.parent().move(new_pos)

    def showMessageScreen(self):
        if self.current_screen is not None:
            self.current_screen.hide()

        message_screen = MessageScreen(self)
        layout = self.parent().layout()
        if layout is not None:
            layout.addWidget(message_screen)
        self.current_screen = message_screen

    def showInitialScreen(self):
        if self.current_screen is not None:
            self.current_screen.hide()

        intial_screen = InitialScreen(self)
        layout = self.parent().layout()
        if layout is not None:
            layout.addWidget(intial_screen)
        self.current_screen = intial_screen
        
class MainWindow(QMainWindow):
    
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.initUI()

    def initUI(self):
        desktop = QApplication.desktop()
        screeen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()
        stacked_widget = QStackedWidget(self)
        initial_screen = InitialScreen()
        message_screen = MessageScreen()
        stacked_widget.addWidget(initial_screen)
        stacked_widget.addWidget(message_screen)
        self.setGeometry(0, 0, screeen_width, screen_height)
        self.setStyleSheet("background-color: black;")
        top_bar = CustomTopBar(self, stacked_widget)
        self.setMenuWidget(top_bar)
        self.setCentralWidget(stacked_widget)

def GraphicalUserInterface():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    GraphicalUserInterface()