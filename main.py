from fastapi import FastAPI,Depends,HTTPException
from fastapi.security import OAuth2PasswordBearer,OAuth2PasswordRequestForm
from sqlalchemy import create_engine,Column,Integer,String
from sqlalchemy.orm import declarative_base,sessionmaker,Session
from auth import hash_password,verify_password,create_token,decode_token

app=FastAPI()

#创建数据库文件
engine=create_engine("sqlite:///todos.db")
Base=declarative_base()
sessionlocal=sessionmaker(bind=engine)
oauth2_scheme=OAuth2PasswordBearer(tokenUrl="login")

#定义数据表
class User(Base):
    __tablename__="users"
    id=Column(Integer,primary_key=True)
    username=Column(String,unique=True)
    password=Column(String)


class Todo(Base):
    __tablename__="todos"
    id=Column(Integer,primary_key=True)
    item=Column(String)
    owner=Column(String)

#创建数据表
Base.metadata.create_all(engine)

#获取数据库连接
def get_db():
    db=sessionlocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token:str=Depends(oauth2_scheme)):
    username=decode_token(token)
    if username is None:
        raise HTTPException(status_code=401,detail="请先登录")
    return username

@app.post("/register")
def register(form_data:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
    existing_user=db.query(User).filter(User.username==form_data.username).first()
    if existing_user:
        raise HTTPException(status_code=400,detail="用户名已存在")
    user=User(username=form_data.username,password=hash_password(form_data.password))
    db.add(user)
    db.commit()
    return {"message":"注册成功"}

@app.post("/login")
def login(form_data:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
    user=db.query(User).filter(User.username==form_data.username).first()
    if not user or not verify_password(form_data.password,user.password):
        raise HTTPException(status_code=401,detail="用户名或密码错误")
    token=create_token({"sub":user.username})
    return {"access_token":token,"token_type":"bearer"}

@app.get("/todos")
def get_todos(db:Session=Depends(get_db),username:str=Depends(get_current_user)):
    todos=db.query(Todo).filter(Todo.owner==username).all()
    return {"todos":todos}

@app.post("/todos")
def create_todos(item:str,db:Session=Depends(get_db),username:str=Depends(get_current_user)):
    todo=Todo(item=item,owner=username)
    db.add(todo)
    db.commit()
    return {"message":"添加成功"}

@app.delete("/todos/{id}")
def delete_todos(id:int,db:Session=Depends(get_db),username:str=Depends(get_current_user)):
    todo=db.query(Todo).filter(Todo.id==id,Todo.owner==username).first()
    if todo:
        db.delete(todo)
        db.commit()
        return {"message":"删除成功"}
    return {"message":"找不到该事项"}

@app.put("/todos/{id}")
def update_todo(id:int,item:str,db:Session=Depends(get_db),username:str=Depends(get_current_user)):
    todo=db.query(Todo).filter(Todo.id==id,Todo.owner==username).first()
    if todo:
        todo.item=item
        db.commit()
        return {"message":"修改成功"}
    return {"message":"找不到该事项"}


