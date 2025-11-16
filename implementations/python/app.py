"""
Электронный дневник - Advanced Edition
FastAPI приложение с аутентификацией, ролями, профилем, поиском и корзиной
"""

from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, JSON, Text, ForeignKey, Date
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta, date
from typing import Optional, List, Dict, Any
from passlib.context import CryptContext
import jwt
import os

# ==================== Configuration ====================
DATABASE_URL = "sqlite:///./diary.db"
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production-2024")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

# ==================== Security ====================
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# ==================== Database Setup ====================
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==================== SQLAlchemy Models ====================

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False)
    class_name = Column(String(50), nullable=False)
    phone = Column(String(20))
    avatar_url = Column(Text)
    role = Column(String(50), default="user")
    is_active = Column(Boolean, default=True)
    preferences = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Subject(Base):
    __tablename__ = "subjects"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String)

class Grade(Base):
    __tablename__ = "grades"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    subject = Column(String)
    value = Column(String)
    date = Column(Date)
    comment = Column(Text, nullable=True)

class Homework(Base):
    __tablename__ = "homework"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    subject = Column(String)
    text = Column(Text)
    deadline = Column(Date)
    status = Column(String(20), default="pending")

class Timetable(Base):
    __tablename__ = "timetable"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    day = Column(String)
    time = Column(String)
    subject = Column(String)
    room = Column(String(10), nullable=True)
    teacher = Column(String(255), nullable=True)

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    price = Column(Float, nullable=False)
    category = Column(String(100), nullable=False, index=True)
    image_url = Column(Text)
    stock = Column(Integer, default=0)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class CartItem(Base):
    __tablename__ = "cart_items"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    quantity = Column(Integer, default=1)
    added_at = Column(DateTime, default=datetime.utcnow)

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    total_amount = Column(Float, nullable=False)
    status = Column(String(50), default="pending")
    delivery_address = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)

class Feedback(Base):
    __tablename__ = "feedback"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    subject = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    rating = Column(Integer)
    status = Column(String(50), default="new")
    created_at = Column(DateTime, default=datetime.utcnow)

class SupportTicket(Base):
    __tablename__ = "support_tickets"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(100))
    priority = Column(String(50), default="medium")
    status = Column(String(50), default="open")
    assigned_to = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text)
    type = Column(String(50))
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

# ==================== Pydantic Models ====================

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str
    class_name: str

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    class_name: str
    phone: Optional[str] = None
    role: str
    is_active: bool
    class Config:
        from_attributes = True

class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None

class PasswordChange(BaseModel):
    old_password: str
    new_password: str

class GradeCreate(BaseModel):
    subject: str
    value: str
    comment: Optional[str] = None

class GradeResponse(BaseModel):
    id: int
    subject: str
    value: str
    date: date
    comment: Optional[str] = None
    class Config:
        from_attributes = True

class HomeworkCreate(BaseModel):
    subject: str
    text: str
    deadline: date

class HomeworkResponse(BaseModel):
    id: int
    subject: str
    text: str
    deadline: date
    status: str
    class Config:
        from_attributes = True

class TimetableCreate(BaseModel):
    day: str
    time: str
    subject: str
    room: Optional[str] = None
    teacher: Optional[str] = None

class TimetableResponse(BaseModel):
    id: int
    day: str
    time: str
    subject: str
    room: Optional[str] = None
    teacher: Optional[str] = None
    class Config:
        from_attributes = True

class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    category: str
    stock: int = 0

class ProductResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    price: float
    category: str
    stock: int
    class Config:
        from_attributes = True

class CartItemCreate(BaseModel):
    product_id: int
    quantity: int = 1

class FeedbackCreate(BaseModel):
    subject: str
    message: str
    rating: Optional[int] = None

class SupportTicketCreate(BaseModel):
    title: str
    description: str
    category: Optional[str] = None
    priority: Optional[str] = "medium"

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

# ==================== FastAPI Setup ====================
app = FastAPI(
    title="Электронный дневник API",
    description="Advanced Student Diary v2.0",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== Utility Functions ====================

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
        return {"user_id": user_id}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

# ==================== Dependencies ====================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    token_data = verify_token(token)
    user = db.query(User).filter(User.id == token_data["user_id"]).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user

def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user

# ==================== Database Initialization ====================

def init_db():
    Base.metadata.create_all(bind=engine)

@app.on_event("startup")
async def startup():
    init_db()

# ==================== Authentication Endpoints ====================

@app.post("/auth/register", response_model=UserResponse, tags=["Authentication"])
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    
    new_user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        name=user_data.name,
        class_name=user_data.class_name,
        role="user"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/auth/login", response_model=TokenResponse, tags=["Authentication"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is inactive")
    
    access_token = create_access_token(data={"sub": user.id})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

# ==================== User Profile Endpoints ====================

@app.get("/users/me", response_model=UserResponse, tags=["Profile"])
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user

@app.put("/users/me", response_model=UserResponse, tags=["Profile"])
def update_profile(
    profile_data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if profile_data.name:
        current_user.name = profile_data.name
    if profile_data.phone:
        current_user.phone = profile_data.phone
    if profile_data.preferences:
        current_user.preferences = profile_data.preferences
    
    current_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(current_user)
    return current_user

@app.post("/users/me/change-password", tags=["Profile"])
def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not verify_password(password_data.old_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect old password")
    
    current_user.password_hash = hash_password(password_data.new_password)
    current_user.updated_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Password changed successfully"}

# ==================== Grades Endpoints ====================

@app.get("/grades", response_model=List[GradeResponse], tags=["Grades"])
def get_grades(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Grade).filter(Grade.user_id == current_user.id).order_by(Grade.date.desc()).all()

@app.post("/grades", response_model=GradeResponse, tags=["Grades"])
def create_grade(
    grade_data: GradeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    new_grade = Grade(
        user_id=current_user.id,
        subject=grade_data.subject,
        value=grade_data.value,
        comment=grade_data.comment,
        date=date.today()
    )
    db.add(new_grade)
    db.commit()
    db.refresh(new_grade)
    return new_grade

@app.get("/grades/statistics", tags=["Grades"])
def get_grade_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    grades = db.query(Grade).filter(Grade.user_id == current_user.id).all()
    
    stats = {}
    for grade in grades:
        if grade.subject not in stats:
            stats[grade.subject] = []
        try:
            stats[grade.subject].append(float(grade.value))
        except ValueError:
            pass
    
    result = {}
    for subject, values in stats.items():
        if values:
            result[subject] = {
                "average": round(sum(values) / len(values), 2),
                "count": len(values),
                "max": max(values),
                "min": min(values)
            }
    
    return result

# ==================== Homework Endpoints ====================

@app.get("/homework", response_model=List[HomeworkResponse], tags=["Homework"])
def get_homework(
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Homework).filter(Homework.user_id == current_user.id)
    
    if status:
        query = query.filter(Homework.status == status)
    
    return query.order_by(Homework.deadline).all()

@app.post("/homework", response_model=HomeworkResponse, tags=["Homework"])
def create_homework(
    hw_data: HomeworkCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    new_hw = Homework(
        user_id=current_user.id,
        subject=hw_data.subject,
        text=hw_data.text,
        deadline=hw_data.deadline
    )
    db.add(new_hw)
    db.commit()
    db.refresh(new_hw)
    return new_hw

@app.put("/homework/{hw_id}/status", tags=["Homework"])
def update_homework_status(
    hw_id: int,
    new_status: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    hw = db.query(Homework).filter(Homework.id == hw_id, Homework.user_id == current_user.id).first()
    if not hw:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    
    hw.status = new_status
    db.commit()
    
    return {"message": f"Homework status updated to {new_status}"}

# ==================== Timetable Endpoints ====================

@app.get("/timetable", response_model=List[TimetableResponse], tags=["Timetable"])
def get_timetable(
    day: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Timetable).filter(Timetable.user_id == current_user.id)
    
    if day:
        query = query.filter(Timetable.day == day)
    
    return query.all()

@app.post("/timetable", response_model=TimetableResponse, tags=["Timetable"])
def create_timetable_entry(
    tt_data: TimetableCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    new_entry = Timetable(
        user_id=current_user.id,
        day=tt_data.day,
        time=tt_data.time,
        subject=tt_data.subject,
        room=tt_data.room,
        teacher=tt_data.teacher
    )
    db.add(new_entry)
    db.commit()
    db.refresh(new_entry)
    return new_entry

# ==================== Search Endpoints ====================

@app.get("/search", tags=["Search"])
def global_search(
    q: str = Query(..., min_length=1),
    category: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    results = {
        "grades": [],
        "homework": [],
        "timetable": [],
        "products": []
    }
    
    grades = db.query(Grade).filter(
        Grade.user_id == current_user.id,
        Grade.subject.ilike(f"%{q}%")
    ).all()
    results["grades"] = [{"id": g.id, "subject": g.subject, "value": g.value} for g in grades]
    
    homework = db.query(Homework).filter(
        Homework.user_id == current_user.id,
        Homework.subject.ilike(f"%{q}%")
    ).all()
    results["homework"] = [{"id": h.id, "subject": h.subject, "text": h.text[:50]} for h in homework]
    
    timetable = db.query(Timetable).filter(
        Timetable.user_id == current_user.id,
        Timetable.subject.ilike(f"%{q}%")
    ).all()
    results["timetable"] = [{"id": t.id, "subject": t.subject, "day": t.day} for t in timetable]
    
    products = db.query(Product).filter(
        Product.name.ilike(f"%{q}%") | Product.description.ilike(f"%{q}%")
    )
    if category:
        products = products.filter(Product.category == category)
    
    results["products"] = [{"id": p.id, "name": p.name, "price": p.price} for p in products.all()]
    
    return results

# ==================== Products Endpoints ====================

@app.get("/products", response_model=List[ProductResponse], tags=["Products"])
def get_products(
    category: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Product)
    
    if category:
        query = query.filter(Product.category == category)
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
    
    return query.all()

@app.get("/products/{product_id}", response_model=ProductResponse, tags=["Products"])
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return product

@app.post("/products", response_model=ProductResponse, tags=["Products"])
def create_product(
    product_data: ProductCreate,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    new_product = Product(
        name=product_data.name,
        description=product_data.description,
        price=product_data.price,
        category=product_data.category,
        stock=product_data.stock,
        created_by=current_user.id
    )
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product

# ==================== Cart Endpoints ====================

@app.get("/cart", tags=["Cart"])
def get_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    items = db.query(CartItem).filter(CartItem.user_id == current_user.id).all()
    return [{"id": i.id, "product_id": i.product_id, "quantity": i.quantity} for i in items]

@app.post("/cart", tags=["Cart"])
def add_to_cart(
    cart_data: CartItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    product = db.query(Product).filter(Product.id == cart_data.product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    
    existing_item = db.query(CartItem).filter(
        CartItem.user_id == current_user.id,
        CartItem.product_id == cart_data.product_id
    ).first()
    
    if existing_item:
        existing_item.quantity += cart_data.quantity
        db.commit()
        db.refresh(existing_item)
        return {"message": "Item quantity updated"}
    
    new_item = CartItem(
        user_id=current_user.id,
        product_id=cart_data.product_id,
        quantity=cart_data.quantity
    )
    db.add(new_item)
    db.commit()
    return {"message": "Item added to cart"}

@app.delete("/cart/{item_id}", tags=["Cart"])
def remove_from_cart(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(CartItem).filter(CartItem.id == item_id, CartItem.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    
    db.delete(item)
    db.commit()
    return {"message": "Item removed from cart"}

@app.post("/cart/checkout", tags=["Cart"])
def checkout(
    delivery_address: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cart_items = db.query(CartItem).filter(CartItem.user_id == current_user.id).all()
    
    if not cart_items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty")
    
    total_amount = 0
    order_items = []
    
    for cart_item in cart_items:
        product = db.query(Product).filter(Product.id == cart_item.product_id).first()
        if not product or product.stock < cart_item.quantity:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Product out of stock")
        
        item_total = product.price * cart_item.quantity
        total_amount += item_total
        
        order_items.append(OrderItem(
            product_id=product.id,
            quantity=cart_item.quantity,
            price=product.price
        ))
        
        product.stock -= cart_item.quantity
    
    new_order = Order(
        user_id=current_user.id,
        total_amount=total_amount,
        delivery_address=delivery_address,
        status="pending"
    )
    
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    
    for order_item in order_items:
        order_item.order_id = new_order.id
        db.add(order_item)
    
    for cart_item in cart_items:
        db.delete(cart_item)
    
    db.commit()
    
    return {"order_id": new_order.id, "total_amount": total_amount, "status": "pending"}

# ==================== Feedback Endpoints ====================

@app.post("/feedback", tags=["Feedback"])
def create_feedback(
    feedback_data: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    new_feedback = Feedback(
        user_id=current_user.id,
        subject=feedback_data.subject,
        message=feedback_data.message,
        rating=feedback_data.rating
    )
    db.add(new_feedback)
    db.commit()
    return {"message": "Feedback submitted successfully"}

@app.get("/feedback", tags=["Feedback"])
def get_feedback(
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    feedback = db.query(Feedback).order_by(Feedback.created_at.desc()).all()
    return [{"id": f.id, "subject": f.subject, "message": f.message, "rating": f.rating, "status": f.status} for f in feedback]

# ==================== Support Tickets Endpoints ====================

@app.post("/support/tickets", tags=["Support"])
def create_support_ticket(
    ticket_data: SupportTicketCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    new_ticket = SupportTicket(
        user_id=current_user.id,
        title=ticket_data.title,
        description=ticket_data.description,
        category=ticket_data.category,
        priority=ticket_data.priority
    )
    db.add(new_ticket)
    db.commit()
    return {"message": "Support ticket created"}

@app.get("/support/tickets", tags=["Support"])
def get_support_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role == "admin":
        tickets = db.query(SupportTicket).all()
    else:
        tickets = db.query(SupportTicket).filter(SupportTicket.user_id == current_user.id).all()
    
    return [{"id": t.id, "title": t.title, "status": t.status, "priority": t.priority} for t in tickets]

@app.put("/support/tickets/{ticket_id}/status", tags=["Support"])
def update_ticket_status(
    ticket_id: int,
    new_status: str,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    
    ticket.status = new_status
    ticket.updated_at = datetime.utcnow()
    db.commit()
    return {"message": f"Ticket status updated to {new_status}"}

# ==================== Notifications Endpoints ====================

@app.get("/notifications", tags=["Notifications"])
def get_notifications(
    unread_only: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    
    if unread_only:
        query = query.filter(Notification.is_read == False)
    
    notifications = query.order_by(Notification.created_at.desc()).all()
    return [{"id": n.id, "title": n.title, "message": n.message, "is_read": n.is_read} for n in notifications]

@app.put("/notifications/{notification_id}/read", tags=["Notifications"])
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()
    
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    
    notification.is_read = True
    db.commit()
    return {"message": "Notification marked as read"}

# ==================== Root Endpoint ====================

@app.get("/", tags=["Info"])
def read_root():
    return {
        "name": "Электронный дневник API",
        "version": "2.0.0",
        "documentation": "/docs",
        "features": [
            "Authentication & Authorization",
            "User Profile Management",
            "Grades & Homework",
            "Timetable",
            "Search",
            "Products & Shopping Cart",
            "Checkout & Orders",
            "Feedback & Support",
            "Notifications"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)



class Homework(Base):
    __tablename__ = "homework"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    subject = Column(String)
    text = Column(String)
    deadline = Column(Date)


class Timetable(Base):
    __tablename__ = "timetable"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    day = Column(String)
    time = Column(String)
    subject = Column(String)


# Создаем таблицы
Base.metadata.create_all(bind=engine)

# ==================== Pydantic Модели ====================
class UserCreate(BaseModel):
    name: str
    class_name: str


class UserResponse(BaseModel):
    id: int
    name: str
    class_name: str

    class Config:
        from_attributes = True


class SubjectCreate(BaseModel):
    name: str


class GradeCreate(BaseModel):
    subject: str
    value: str
    date: date
    comment: Optional[str] = None


class GradeResponse(BaseModel):
    id: int
    subject: str
    value: str
    date: date
    comment: Optional[str]

    class Config:
        from_attributes = True


class HomeworkCreate(BaseModel):
    subject: str
    text: str
    deadline: date


class HomeworkResponse(BaseModel):
    id: int
    subject: str
    text: str
    deadline: date

    class Config:
        from_attributes = True


class TimetableCreate(BaseModel):
    day: str
    time: str
    subject: str


class TimetableResponse(BaseModel):
    id: int
    day: str
    time: str
    subject: str

    class Config:
        from_attributes = True


class StatisticsResponse(BaseModel):
    subject: str
    average: float
    count: int


# ==================== FastAPI приложение ====================
app = FastAPI(title="Электронный дневник", version="1.0.0")

# CORS для фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==================== User Routes ====================
@app.post("/api/users", response_model=UserResponse)
def create_user(user: UserCreate, db: Session = SessionLocal()):
    db_user = User(name=user.name, class_name=user.class_name)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@app.get("/api/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = SessionLocal()):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.get("/api/users/name/{name}", response_model=UserResponse)
def get_user_by_name(name: str, db: Session = SessionLocal()):
    user = db.query(User).filter(User.name == name).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# ==================== Subject Routes ====================
@app.post("/api/users/{user_id}/subjects", response_model=dict)
def add_subject(user_id: int, subject: SubjectCreate, db: Session = SessionLocal()):
    db_subject = Subject(user_id=user_id, name=subject.name)
    db.add(db_subject)
    db.commit()
    return {"id": db_subject.id, "name": db_subject.name}


@app.get("/api/users/{user_id}/subjects")
def get_subjects(user_id: int, db: Session = SessionLocal()):
    subjects = db.query(Subject).filter(Subject.user_id == user_id).all()
    return [s.name for s in subjects]


# ==================== Grade Routes ====================
@app.post("/api/users/{user_id}/grades", response_model=GradeResponse)
def add_grade(user_id: int, grade: GradeCreate, db: Session = SessionLocal()):
    db_grade = Grade(
        user_id=user_id,
        subject=grade.subject,
        value=grade.value,
        date=grade.date,
        comment=grade.comment
    )
    db.add(db_grade)
    db.commit()
    db.refresh(db_grade)
    return db_grade


@app.get("/api/users/{user_id}/grades", response_model=List[GradeResponse])
def get_grades(user_id: int, db: Session = SessionLocal()):
    grades = db.query(Grade).filter(Grade.user_id == user_id).order_by(Grade.date.desc()).all()
    return grades


@app.delete("/api/users/{user_id}/grades/{grade_id}")
def delete_grade(user_id: int, grade_id: int, db: Session = SessionLocal()):
    grade = db.query(Grade).filter(Grade.id == grade_id, Grade.user_id == user_id).first()
    if not grade:
        raise HTTPException(status_code=404, detail="Grade not found")
    db.delete(grade)
    db.commit()
    return {"message": "Grade deleted"}


@app.get("/api/users/{user_id}/grades/statistics")
def get_statistics(user_id: int, db: Session = SessionLocal()):
    grades = db.query(Grade).filter(Grade.user_id == user_id).all()
    stats = {}
    
    for grade in grades:
        if grade.subject not in stats:
            stats[grade.subject] = []
        try:
            stats[grade.subject].append(float(grade.value))
        except ValueError:
            pass
    
    result = []
    for subject, values in stats.items():
        if values:
            avg = sum(values) / len(values)
            result.append({
                "subject": subject,
                "average": round(avg, 2),
                "count": len(values)
            })
    
    return result


# ==================== Homework Routes ====================
@app.post("/api/users/{user_id}/homework", response_model=HomeworkResponse)
def add_homework(user_id: int, hw: HomeworkCreate, db: Session = SessionLocal()):
    db_hw = Homework(
        user_id=user_id,
        subject=hw.subject,
        text=hw.text,
        deadline=hw.deadline
    )
    db.add(db_hw)
    db.commit()
    db.refresh(db_hw)
    return db_hw


@app.get("/api/users/{user_id}/homework", response_model=List[HomeworkResponse])
def get_homework(user_id: int, db: Session = SessionLocal()):
    homework = db.query(Homework).filter(Homework.user_id == user_id).order_by(Homework.deadline).all()
    return homework


@app.delete("/api/users/{user_id}/homework/{hw_id}")
def delete_homework(user_id: int, hw_id: int, db: Session = SessionLocal()):
    hw = db.query(Homework).filter(Homework.id == hw_id, Homework.user_id == user_id).first()
    if not hw:
        raise HTTPException(status_code=404, detail="Homework not found")
    db.delete(hw)
    db.commit()
    return {"message": "Homework deleted"}


# ==================== Timetable Routes ====================
@app.post("/api/users/{user_id}/timetable", response_model=TimetableResponse)
def add_timetable(user_id: int, tt: TimetableCreate, db: Session = SessionLocal()):
    db_tt = Timetable(
        user_id=user_id,
        day=tt.day,
        time=tt.time,
        subject=tt.subject
    )
    db.add(db_tt)
    db.commit()
    db.refresh(db_tt)
    return db_tt


@app.get("/api/users/{user_id}/timetable", response_model=List[TimetableResponse])
def get_timetable(user_id: int, db: Session = SessionLocal()):
    timetable = db.query(Timetable).filter(Timetable.user_id == user_id).all()
    return timetable


# ==================== Здоровье ====================
@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "Сервер работает"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
