import sys
from PyQt5.QtWidgets import (
    QApplication, QLabel, QWidget, QTextEdit, QVBoxLayout, QHBoxLayout,
    QPushButton, QGraphicsBlurEffect, QLineEdit, QScrollArea, QFrame
)
from PyQt5.QtCore import Qt, QTimer, QSize, QPoint, QPropertyAnimation, QEasingCurve, QEvent, QObject, pyqtSignal, QRect
from PyQt5.QtGui import QMovie, QColor, QPalette, QIcon, QPixmap, QFont, QCursor, QPainter, QImage
from pynput import mouse

gif_path = "image-unscreen.gif"


class GlobalClickListener(QObject):
    """System-wide mouse click listener using pynput"""
    click_detected = pyqtSignal(int, int)
    
    def __init__(self, chat_window=None, bot_character=None):
        super().__init__()
        self.listener = None
        self.chat_window = chat_window
        self.bot_character = bot_character
        
    def start(self):
        """Start listening for global mouse clicks"""
        self.listener = mouse.Listener(on_click=self.on_click)
        self.listener.start()
        
    def stop(self):
        """Stop listening"""
        if self.listener:
            self.listener.stop()
    
    def is_click_on_ui(self, x, y):
        """Check if click is on chat interface or bot"""
        if self.chat_window and self.chat_window.isVisible():
            chat_rect = self.chat_window.geometry()
            chat_pos = self.chat_window.pos()
            if (chat_pos.x() <= x <= chat_pos.x() + chat_rect.width() and
                chat_pos.y() <= y <= chat_pos.y() + chat_rect.height()):
                print("🚫 Click on chat interface - ignoring")
                return True
        
        if self.bot_character:
            bot_rect = self.bot_character.geometry()
            bot_pos = self.bot_character.pos()
            if (bot_pos.x() <= x <= bot_pos.x() + bot_rect.width() and
                bot_pos.y() <= y <= bot_pos.y() + bot_rect.height()):
                print("🤖 Click on bot - opening chat")
                return True
        
        return False
    
    def on_click(self, x, y, button, pressed):
        """Called when mouse is clicked anywhere on screen"""
        if pressed and button == mouse.Button.left:
            if self.is_click_on_ui(x, y):
                return
            
            print(f"🎯 Global click detected at: X={x}, Y={y}")
            self.click_detected.emit(x, y)


class BlurredBackground(QLabel):
    """Widget that captures and blurs the background"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
    def update_background(self, x, y, width, height):
        """Capture and blur the screen behind this widget"""
        screen = QApplication.primaryScreen()
        screenshot = screen.grabWindow(0, x, y, width, height)
        
        # Convert to QImage for blur processing
        image = screenshot.toImage()
        
        # Apply blur effect
        blurred = self.blur_image(image, 20)
        
        # Set as pixmap
        self.setPixmap(QPixmap.fromImage(blurred))
        
    def blur_image(self, image, radius):
        """Simple box blur"""
        # For better performance, we'll use a simple approach
        # In production, you might want to use PIL or other libraries
        return image  # Simplified - actual blur would need more processing


class ChatInterface(QWidget):
    def __init__(self, bot_character=None):
        super().__init__()
        self.messages = []
        self.bot_character = bot_character
        self.initUI()

    def initUI(self):
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(750, 450)

        # Main container
        self.container = QFrame(self)
        self.container.setGeometry(0, 0, 750, 450)
        self.container.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(70, 70, 110, 0.7),
                    stop:1 rgba(45, 45, 85, 0.7));
                border-radius: 28px;
                border: 2px solid rgba(255, 255, 255, 0.25);
            }
        """)

        main_layout = QVBoxLayout(self.container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background: rgba(255, 255, 255, 0.08);
                width: 10px;
                margin: 5px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 0.25);
                border-radius: 5px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(255, 255, 255, 0.35);
            }
        """)

        self.messages_widget = QWidget()
        self.messages_widget.setStyleSheet("background: transparent;")
        self.messages_layout = QVBoxLayout(self.messages_widget)
        self.messages_layout.setContentsMargins(28, 20, 28, 20)
        self.messages_layout.setSpacing(16)
        self.messages_layout.addStretch()
        scroll.setWidget(self.messages_widget)
        self.scroll_area = scroll

        # Action buttons
        action_container = QWidget()
        action_container.setStyleSheet("background: transparent;")
        action_layout = QHBoxLayout(action_container)
        action_layout.setContentsMargins(28, 12, 28, 18)
        action_layout.setSpacing(12)

        suggest_btn = QPushButton("✨ What should I say?")
        suggest_btn.setFont(QFont("Segoe UI", 12))
        suggest_btn.setFixedHeight(42)
        suggest_btn.setCursor(Qt.PointingHandCursor)
        suggest_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.18);
                color: white;
                border: 1.5px solid rgba(255, 255, 255, 0.25);
                border-radius: 21px;
                padding: 0 20px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 0.25);
            }
        """)

        followup_btn = QPushButton("💬 Follow-up questions")
        followup_btn.setFont(QFont("Segoe UI", 12))
        followup_btn.setFixedHeight(42)
        followup_btn.setCursor(Qt.PointingHandCursor)
        followup_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.18);
                color: white;
                border: 1.5px solid rgba(255, 255, 255, 0.25);
                border-radius: 21px;
                padding: 0 20px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 0.25);
            }
        """)

        action_layout.addWidget(suggest_btn)
        action_layout.addWidget(followup_btn)

        # Input area
        input_container = QWidget()
        input_container.setFixedHeight(95)
        input_container.setStyleSheet("""
            QWidget {
                background: rgba(255, 255, 255, 0.12);
                border-bottom-left-radius: 28px;
                border-bottom-right-radius: 28px;
                border-top: 1.5px solid rgba(255, 255, 255, 0.18);
            }
        """)
        input_layout = QHBoxLayout(input_container)
        input_layout.setContentsMargins(22, 22, 22, 22)
        input_layout.setSpacing(12)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Ask, ⌘E to start typing")
        self.input_field.setFixedHeight(52)
        self.input_field.setFont(QFont("Segoe UI", 12))
        self.input_field.setStyleSheet("""
            QLineEdit {
                background: rgba(255, 255, 255, 0.2);
                border-radius: 26px;
                padding: 0 24px;
                color: white;
                border: 1.5px solid rgba(255, 255, 255, 0.25);
                font-weight: 400;
            }
            QLineEdit:focus {
                border: 2px solid rgba(120, 160, 255, 0.8);
                background: rgba(255, 255, 255, 0.25);
            }
        """)
        self.input_field.returnPressed.connect(self.send_message)

        input_layout.addWidget(self.input_field)

        # Combine layout
        main_layout.addWidget(scroll, 1)
        main_layout.addWidget(action_container)
        main_layout.addWidget(input_container)

        self.add_bot_message("Hey, I'm Jarvis. What's up?")

        self.stay_on_top_timer = QTimer(self)
        self.stay_on_top_timer.timeout.connect(self.ensure_on_top)
        self.stay_on_top_timer.start(1000)

        self.hide()

    def ensure_on_top(self):
        if self.isVisible():
            self.raise_()

    def add_message_bubble(self, text, is_user=True):
        bubble = QLabel(text)
        bubble.setWordWrap(True)
        bubble.setFont(QFont("Segoe UI", 10))

        if is_user:
            bubble.setMaximumWidth(450)
            bubble.setMinimumWidth(100)
            bubble.setStyleSheet("""
                QLabel {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 rgba(80, 140, 255, 0.9),
                        stop:1 rgba(60, 120, 255, 0.9));
                    color: white;
                    border-radius: 16px;
                    padding: 8px 14px;
                    font-weight: 400;
                }
            """)
            bubble.setAlignment(Qt.AlignRight)
            container = QWidget()
            container.setStyleSheet("background: transparent;")
            layout = QHBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addStretch()
            layout.addWidget(bubble)
        else:
            # Bot messages - no background, no container, just text
            bubble.setMaximumWidth(694)  # 750 - (28*2) = 694 (full width minus margins)
            bubble.setMinimumWidth(100)
            bubble.setStyleSheet("""
                QLabel {
                    color: white;
                    padding: 0px;
                    font-weight: 400;
                    background: transparent;
                    border: none;
                }
            """)
            bubble.setAlignment(Qt.AlignLeft | Qt.AlignTop)

        self.messages_layout.insertWidget(self.messages_layout.count() - 1, bubble if not is_user else container)
        QTimer.singleShot(50, lambda: self.scroll_area.verticalScrollBar().setValue(
            self.scroll_area.verticalScrollBar().maximum()
        ))

    def add_user_message(self, text):
        self.add_message_bubble(text, is_user=True)
        self.messages.append({"role": "user", "content": text})

    def add_bot_message(self, text):
        self.add_message_bubble(text, is_user=False)
        self.messages.append({"role": "bot", "content": text})

    def send_message(self):
        text = self.input_field.text().strip()
        if text:
            self.add_user_message(text)
            self.input_field.clear()
            QTimer.singleShot(800, lambda: self.add_bot_message(
                "I'm processing your request..."
            ))

    def close_chat(self):
        self.hide()
        if hasattr(self, "bot_character") and self.bot_character:
            self.bot_character.shift_hover_range_down()

    def showEvent(self, event):
        super().showEvent(event)
        self.raise_()
        self.activateWindow()
        
        self.setWindowOpacity(0)
        self.fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self.fade_anim.setDuration(250)
        self.fade_anim.setStartValue(0)
        self.fade_anim.setEndValue(1)
        self.fade_anim.setEasingCurve(QEasingCurve.OutCubic)
        self.fade_anim.start()

    def hideEvent(self, event):
        if self.bot_character and self.bot_character.is_shifted:
            self.bot_character.shift_hover_range_down()
        super().hideEvent(event)


class HoverCharacter(QLabel):
    def __init__(self, chat_window):
        super().__init__()
        self.chat_window = chat_window

        self.movie = QMovie(gif_path)
        if not self.movie.isValid():
            print("⚠️ Could not load GIF – check file path or format.")
        self.setMovie(self.movie)
        self.setScaledContents(True)
        self.movie.setScaledSize(QSize(200, 350))
        self.movie.start()

        self.setWindowFlags(Qt.FramelessWindowHint |
                            Qt.WindowStaysOnTopHint |
                            Qt.SubWindow |
                            Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_OpaquePaintEvent, False)
        self.setAttribute(Qt.WA_PaintOnScreen, False)

        self.resize(200, 350)
        self.setCursor(Qt.PointingHandCursor)

        screen = QApplication.primaryScreen().geometry()
        self.x_pos = screen.width() - 250

        self.default_center_y = screen.height() / 2
        self.shifted_center_y = screen.height() / 4
        self.center_y = self.default_center_y
        self.hover_range = 30
        self.is_shifted = False

        self.y_pos = self.center_y
        self.direction = 1

        self.on_mission = False
        self.original_x = self.x_pos
        self.original_y = self.y_pos

        self.move(int(self.x_pos), int(self.y_pos))

        self.stay_on_top_timer = QTimer(self)
        self.stay_on_top_timer.timeout.connect(lambda: self.raise_())
        self.stay_on_top_timer.start(1000)

        self.show()

        self.hover_timer = QTimer()
        self.hover_timer.timeout.connect(self.hover)
        self.hover_timer.start(30)

        self.current_animation = None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.chat_window.isVisible():
                self.chat_window.hide()
            else:
                # Position chat window to the left of the bot
                bot_x = self.pos().x()
                bot_y = self.pos().y()
                
                # Calculate chat position (to the left of bot with some spacing)
                chat_x = bot_x - 750 - 20  # 750 is chat width, 20 is spacing
                chat_y = bot_y - 50  # Align roughly with bot's vertical position
                
                # Make sure chat doesn't go off-screen
                screen = QApplication.primaryScreen().geometry()
                if chat_x < 0:
                    chat_x = bot_x + 200 + 20  # Position to the right if no space on left
                if chat_y < 0:
                    chat_y = 0
                if chat_y + 450 > screen.height():
                    chat_y = screen.height() - 450
                
                self.chat_window.move(int(chat_x), int(chat_y))
                self.chat_window.show()
                self.shift_hover_range_up()

    def hover(self):
        if not self.on_mission:
            self.y_pos += 0.6 * self.direction
            if self.y_pos > self.center_y + self.hover_range:
                self.direction = -1
            elif self.y_pos < self.center_y - self.hover_range:
                self.direction = 1
            self.move(int(self.x_pos), int(self.y_pos))

    def handle_global_click(self, x, y):
        if not self.on_mission:
            self.move_to_position(x, y)
        else:
            print("⏳ Bot is busy, ignoring click...")

    def move_to_position(self, click_x, click_y):
        if self.on_mission:
            return
        
        self.on_mission = True
        self.hover_timer.stop()
        
        self.original_x = self.x_pos
        self.original_y = self.y_pos
        
        target_x = click_x - 100
        target_y = click_y - 175
        
        print(f"🤖 Bot moving from ({int(self.x_pos)}, {int(self.y_pos)}) to ({target_x}, {target_y})")
        
        self.raise_()
        self.activateWindow()
        
        if self.current_animation:
            self.current_animation.stop()
        
        self.current_animation = QPropertyAnimation(self, b"pos")
        self.current_animation.setDuration(1000)
        self.current_animation.setStartValue(self.pos())
        self.current_animation.setEndValue(QPoint(int(target_x), int(target_y)))
        self.current_animation.setEasingCurve(QEasingCurve.InOutCubic)

        def keep_on_top():
            if self.on_mission:
                self.raise_()
                self.activateWindow()
        
        self.raise_timer = QTimer()
        self.raise_timer.timeout.connect(keep_on_top)
        self.raise_timer.start(100)

        def on_arrival():
            self.x_pos = target_x
            self.y_pos = target_y
            print(f"✅ Bot arrived at ({int(self.x_pos)}, {int(self.y_pos)})! Waiting 5 seconds...")
            
            # Open chat interface near the bot
            bot_x = self.pos().x()
            bot_y = self.pos().y()
            
            # Position chat to the left of bot
            chat_x = bot_x - 750 - 20  # 750 is chat width, 20 is spacing
            chat_y = bot_y - 50
            
            # Make sure chat doesn't go off-screen
            screen = QApplication.primaryScreen().geometry()
            if chat_x < 0:
                chat_x = bot_x + 200 + 20  # Position to the right if no space on left
            if chat_y < 0:
                chat_y = 0
            if chat_y + 450 > screen.height():
                chat_y = screen.height() - 450
            
            self.chat_window.move(int(chat_x), int(chat_y))
            self.chat_window.show()
            
            # Wait 5 seconds then close chat and return bot
            QTimer.singleShot(5000, self.close_and_return)
        
        self.current_animation.finished.connect(on_arrival)
        self.current_animation.start()

    def close_and_return(self):
        """Close chat interface and return bot to original position"""
        print("🔒 Closing chat interface...")
        self.chat_window.hide()
        QTimer.singleShot(300, self.return_to_original)  # Small delay after closing chat

    def return_to_original(self):
        print(f"🔙 Bot returning from ({int(self.x_pos)}, {int(self.y_pos)}) to ({int(self.original_x)}, {int(self.original_y)})...")
        
        if hasattr(self, 'raise_timer'):
            self.raise_timer.stop()
        
        if self.current_animation:
            self.current_animation.stop()
        
        self.current_animation = QPropertyAnimation(self, b"pos")
        self.current_animation.setDuration(1000)
        self.current_animation.setStartValue(self.pos())
        self.current_animation.setEndValue(QPoint(int(self.original_x), int(self.original_y)))
        self.current_animation.setEasingCurve(QEasingCurve.InOutCubic)

        def on_return():
            self.x_pos = self.original_x
            self.y_pos = self.original_y
            self.on_mission = False
            self.hover_timer.start(30)
            print(f"✨ Bot back to hovering at ({int(self.x_pos)}, {int(self.y_pos)})!")
        
        self.current_animation.finished.connect(on_return)
        self.current_animation.start()

    def shift_hover_range_up(self):
        if self.is_shifted or self.on_mission:
            return
        
        self.is_shifted = True
        self.center_y = self.shifted_center_y

        if self.current_animation:
            self.current_animation.stop()

        self.current_animation = QPropertyAnimation(self, b"pos")
        self.current_animation.setDuration(700)
        self.current_animation.setStartValue(self.pos())
        self.current_animation.setEndValue(QPoint(int(self.x_pos), int(self.center_y)))
        self.current_animation.setEasingCurve(QEasingCurve.OutCubic)

        def on_shift_complete():
            self.y_pos = self.center_y
        
        self.current_animation.finished.connect(on_shift_complete)
        self.current_animation.start()

    def shift_hover_range_down(self):
        if not self.is_shifted or self.on_mission:
            return
        
        self.is_shifted = False
        self.center_y = self.default_center_y

        if self.current_animation:
            self.current_animation.stop()

        self.current_animation = QPropertyAnimation(self, b"pos")
        self.current_animation.setDuration(700)
        self.current_animation.setStartValue(self.pos())
        self.current_animation.setEndValue(QPoint(int(self.x_pos), int(self.center_y)))
        self.current_animation.setEasingCurve(QEasingCurve.OutCubic)

        def on_shift_complete():
            self.y_pos = self.center_y
        
        self.current_animation.finished.connect(on_shift_complete)
        self.current_animation.start()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    chat_window = ChatInterface()
    character = HoverCharacter(chat_window)
    chat_window.bot_character = character
    
    click_listener = GlobalClickListener(chat_window, character)
    click_listener.click_detected.connect(character.handle_global_click)
    click_listener.start()
    
    print("🚀 App started!")
    print("🤖 Click the bot character to open/close chat interface")
    print("🎯 Click anywhere else on screen to send the bot there")
    print(f"📍 Bot starting at: X={int(character.x_pos)}, Y={int(character.y_pos)}")
    
    sys.exit(app.exec_())