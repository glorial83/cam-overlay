import sys
import cv2
from PyQt6.QtWidgets import QApplication, QMainWindow, QLabel
from PyQt6.QtCore import QTimer, Qt, QPoint
from PyQt6.QtGui import QImage, QPixmap, QPainter, QPainterPath

class CircleCamOverlay(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # --- 초기 설정 ---
        self.size = 300  # 최초 원형 캠 지름 (기본 크기)
        self.min_size = 150  # 최소 크기 제한
        self.max_size = 600  # 최대 크기 제한
        self.scale_step = 20  # 휠 1칸당 크기 변화량
        
        # 1. 창 설정 (테두리 제거, 항상 위, 배경 투명화)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.SubWindow)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(self.size, self.size)
        
        # 2. 캠 화면을 표시할 라벨 생성
        self.label = QLabel(self)
        self.label.resize(self.size, self.size)
        
        # 3. 캠 객체 설정 (해상도는 넉넉하게 고해상도로 받아옵니다)
        self.vid = cv2.VideoCapture(0)
        self.vid.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.vid.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        # 4. 타이머 설정 (10ms 마다 업데이트)
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(10)
        
        # 드래그 이동용 변수
        self.drag_position = QPoint()

    def update_frame(self):
        ret, frame = self.vid.read()
        if ret:
            # 1:1 정방형 크롭
            h, w, _ = frame.shape
            min_dim = min(h, w)
            start_x = (w - min_dim) // 2
            start_y = (h - min_dim) // 2
            frame = frame[start_y:start_y+min_dim, start_x:start_x+min_dim]
            
            # 현재 self.size 크기에 맞게 실시간 리사이즈
            frame = cv2.resize(frame, (self.size, self.size))
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # OpenCV 프레임을 QImage로 변환
            q_img = QImage(frame.data, self.size, self.size, self.size * 3, QImage.Format.Format_RGB888)
            pixmap = QPixmap.fromImage(q_img)
            
            # 마스크를 이용해 원형으로 자르기 (안티앨리어싱 적용)
            target = QPixmap(self.size, self.size)
            target.fill(Qt.GlobalColor.transparent)
            
            painter = QPainter(target)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            
            path = QPainterPath()
            path.addEllipse(0, 0, self.size, self.size)
            painter.setClipPath(path)
            painter.drawPixmap(0, 0, pixmap)
            painter.end()
            
            self.label.setPixmap(target)

    # 휠 굴림 이벤트: 실시간 크기 조절 기능
    def wheelEvent(self, event):
        # 휠 방향 확인 (양수: 위로 굴림, 음수: 아래로 굴림)
        angle = event.angleDelta().y()
        
        # 마우스 커서 중심 유지를 위한 이전 좌표 저장
        old_pos = self.pos()
        old_size = self.size

        if angle > 0:
            # 크기 키우기 (최대 제한 확인)
            self.size = min(self.max_size, self.size + self.scale_step)
        else:
            # 크기 줄이기 (최소 제한 확인)
            self.size = max(self.min_size, self.size - self.scale_step)
            
        # 크기가 변했을 때만 UI 업데이트 및 중심점 보정
        if old_size != self.size:
            self.resize(self.size, self.size)
            self.label.resize(self.size, self.size)
            
            # 크기가 커지거나 작아질 때 마우스 커서 위치를 기준으로 자연스럽게 조절되도록 좌표 보정
            delta = (self.size - old_size) // 2
            self.move(old_pos.x() - delta, old_pos.y() - delta)
            
        event.accept()

    # 마우스 클릭 및 드래그 이동 기능
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.vid.release()
            self.close()
        elif event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    overlay = CircleCamOverlay()
    overlay.show()
    sys.exit(app.exec())
