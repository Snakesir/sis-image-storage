"""
索引存储模块 - 处理JSON和SQLite索引的读写
"""
import json
import logging
import sqlite3
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
from datetime import datetime
import hashlib
import os

logger = logging.getLogger(__name__)

class IndexStore:
    """索引存储基类"""
    
    def __init__(self, output_path: Union[str, Path]):
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
    
    def save(self, data: Dict[str, Any]) -> bool:
        """保存索引数据"""
        raise NotImplementedError
    
    def load(self) -> Optional[Dict[str, Any]]:
        """加载索引数据"""
        raise NotImplementedError

class JSONIndexStore(IndexStore):
    """JSON格式索引存储"""
    
    def save(self, data: Dict[str, Any]) -> bool:
        """保存为JSON文件"""
        try:
            # 添加元数据
            if 'version' not in data:
                data['version'] = 1
            if 'created_at' not in data:
                data['created_at'] = datetime.now().isoformat()
            
            with open(self.output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"索引已保存到: {self.output_path}")
            return True
            
        except Exception as e:
            logger.error(f"保存JSON索引失败: {e}")
            return False
    
    def load(self) -> Optional[Dict[str, Any]]:
        """从JSON文件加载"""
        try:
            if not self.output_path.exists():
                logger.warning(f"索引文件不存在: {self.output_path}")
                return None
            
            with open(self.output_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"索引已从 {self.output_path} 加载")
            return data
            
        except Exception as e:
            logger.error(f"加载JSON索引失败: {e}")
            return False

class SQLiteIndexStore(IndexStore):
    """SQLite格式索引存储（可选）"""
    
    def __init__(self, output_path: Union[str, Path]):
        super().__init__(output_path)
        self.db_path = self.output_path.with_suffix('.db')
        self._init_db()
    
    def _init_db(self):
        """初始化数据库表结构"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 创建照片表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS photos (
                    photo_id TEXT PRIMARY KEY,
                    path TEXT NOT NULL,
                    width INTEGER,
                    height INTEGER,
                    hash64 TEXT,
                    bucket TEXT,
                    size_bytes INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建聚类表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS clusters (
                    cluster_id TEXT PRIMARY KEY,
                    method TEXT,
                    threshold REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建聚类成员表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cluster_members (
                    cluster_id TEXT,
                    photo_id TEXT,
                    FOREIGN KEY (cluster_id) REFERENCES clusters (cluster_id),
                    FOREIGN KEY (photo_id) REFERENCES photos (photo_id),
                    PRIMARY KEY (cluster_id, photo_id)
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"初始化SQLite数据库失败: {e}")
    
    def save(self, data: Dict[str, Any]) -> bool:
        """保存到SQLite数据库"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 清空现有数据
            cursor.execute("DELETE FROM cluster_members")
            cursor.execute("DELETE FROM clusters")
            cursor.execute("DELETE FROM photos")
            
            # 插入照片数据
            if 'photos' in data:
                for photo in data['photos']:
                    cursor.execute('''
                        INSERT INTO photos (photo_id, path, width, height, hash64, bucket, size_bytes)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        photo['photo_id'],
                        photo['path'],
                        photo.get('w'),
                        photo.get('h'),
                        photo.get('hash64'),
                        photo.get('bucket'),
                        photo.get('size_bytes', 0)
                    ))
            
            # 插入聚类数据
            if 'coarse_clusters' in data:
                for cluster in data['coarse_clusters']:
                    cursor.execute('''
                        INSERT INTO clusters (cluster_id, method, threshold)
                        VALUES (?, ?, ?)
                    ''', (
                        cluster['cluster_id'],
                        cluster['method'],
                        cluster.get('threshold', 0)
                    ))
                    
                    # 插入聚类成员
                    for member_id in cluster['members']:
                        cursor.execute('''
                            INSERT INTO cluster_members (cluster_id, photo_id)
                            VALUES (?, ?)
                        ''', (cluster['cluster_id'], member_id))
            
            conn.commit()
            conn.close()
            
            logger.info(f"索引已保存到SQLite: {self.db_path}")
            return True
            
        except Exception as e:
            logger.error(f"保存SQLite索引失败: {e}")
            return False
    
    def load(self) -> Optional[Dict[str, Any]]:
        """从SQLite数据库加载"""
        try:
            if not self.db_path.exists():
                logger.warning(f"SQLite数据库不存在: {self.db_path}")
                return None
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 加载照片数据
            cursor.execute("SELECT * FROM photos")
            photos = []
            for row in cursor.fetchall():
                photos.append({
                    'photo_id': row[0],
                    'path': row[1],
                    'w': row[2],
                    'h': row[3],
                    'hash64': row[4],
                    'bucket': row[5],
                    'size_bytes': row[6]
                })
            
            # 加载聚类数据
            cursor.execute("SELECT * FROM clusters")
            clusters = []
            for row in cursor.fetchall():
                cluster_id = row[0]
                cursor.execute("SELECT photo_id FROM cluster_members WHERE cluster_id = ?", (cluster_id,))
                members = [member[0] for member in cursor.fetchall()]
                
                clusters.append({
                    'cluster_id': cluster_id,
                    'method': row[1],
                    'threshold': row[2],
                    'members': members
                })
            
            conn.close()
            
            data = {
                'version': 1,
                'photos': photos,
                'coarse_clusters': clusters
            }
            
            logger.info(f"索引已从SQLite加载: {self.db_path}")
            return data
            
        except Exception as e:
            logger.error(f"加载SQLite索引失败: {e}")
            return None

def generate_photo_id(file_path: Union[str, Path], file_size: int, mtime: float) -> str:
    """生成照片唯一标识符"""
    path_str = str(file_path)
    content = f"{path_str}|{file_size}|{mtime}"
    return hashlib.sha1(content.encode()).hexdigest()

def create_index_store(output_path: Union[str, Path], use_sqlite: bool = False) -> IndexStore:
    """创建索引存储实例"""
    if use_sqlite:
        return SQLiteIndexStore(output_path)
    else:
        return JSONIndexStore(output_path)
