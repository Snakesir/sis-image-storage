"""
嵌入向量模块 - 支持TFLite、TensorFlow和ONNX Runtime的回退机制
"""
import logging
import numpy as np
from pathlib import Path
from typing import Optional, Union, List, Tuple
import os

logger = logging.getLogger(__name__)

class EmbeddingExtractor:
    """嵌入向量提取器基类"""
    
    def __init__(self, model_path: Union[str, Path]):
        self.model_path = Path(model_path)
        self.model = None
        self.input_shape = None
        self.feature_dim = None
    
    def load_model(self) -> bool:
        """加载模型"""
        raise NotImplementedError
    
    def extract_features(self, images: List[np.ndarray]) -> np.ndarray:
        """提取特征向量"""
        raise NotImplementedError
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """预处理图像"""
        raise NotImplementedError

class TFLiteExtractor(EmbeddingExtractor):
    """TFLite模型特征提取器"""
    
    def __init__(self, model_path: Union[str, Path]):
        super().__init__(model_path)
        self.interpreter = None
    
    def load_model(self) -> bool:
        """加载TFLite模型"""
        try:
            import tflite_runtime.interpreter as tflite
            
            if not self.model_path.exists():
                logger.error(f"TFLite模型文件不存在: {self.model_path}")
                return False
            
            self.interpreter = tflite.Interpreter(model_path=str(self.model_path))
            self.interpreter.allocate_tensors()
            
            # 获取输入输出信息
            input_details = self.interpreter.get_input_details()
            output_details = self.interpreter.get_output_details()
            
            self.input_shape = input_details[0]['shape']
            self.feature_dim = output_details[0]['shape'][-1]
            
            logger.info(f"TFLite模型加载成功: {self.model_path}")
            logger.info(f"输入形状: {self.input_shape}, 特征维度: {self.feature_dim}")
            return True
            
        except ImportError:
            logger.warning("tflite_runtime未安装，尝试回退到tensorflow")
            return False
        except Exception as e:
            logger.error(f"加载TFLite模型失败: {e}")
            return False
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """预处理图像为模型输入格式"""
        # 调整大小到模型输入尺寸
        target_size = (self.input_shape[1], self.input_shape[2])
        resized = cv2.resize(image, target_size)
        
        # 归一化到[0,1]
        normalized = resized.astype(np.float32) / 255.0
        
        # 添加batch维度
        if len(normalized.shape) == 3:
            normalized = np.expand_dims(normalized, axis=0)
        
        return normalized
    
    def extract_features(self, images: List[np.ndarray]) -> np.ndarray:
        """提取特征向量"""
        if self.interpreter is None:
            raise RuntimeError("模型未加载")
        
        features = []
        batch_size = 1  # TFLite通常不支持批处理
        
        for image in images:
            # 预处理
            input_data = self.preprocess_image(image)
            
            # 设置输入
            self.interpreter.set_tensor(
                self.interpreter.get_input_details()[0]['index'], 
                input_data
            )
            
            # 推理
            self.interpreter.invoke()
            
            # 获取输出
            output_data = self.interpreter.get_tensor(
                self.interpreter.get_output_details()[0]['index']
            )
            
            # L2归一化
            feature = output_data.flatten()
            feature = feature / (np.linalg.norm(feature) + 1e-8)
            features.append(feature)
        
        return np.array(features)

class TensorFlowExtractor(EmbeddingExtractor):
    """TensorFlow模型特征提取器（回退方案）"""
    
    def __init__(self, model_path: Union[str, Path]):
        super().__init__(model_path)
        self.model = None
    
    def load_model(self) -> bool:
        """加载TensorFlow模型"""
        try:
            import tensorflow as tf
            
            if not self.model_path.exists():
                logger.error(f"TensorFlow模型文件不存在: {self.model_path}")
                return False
            
            # 尝试加载SavedModel
            try:
                self.model = tf.saved_model.load(str(self.model_path))
                logger.info("TensorFlow SavedModel加载成功")
            except:
                # 尝试加载.h5文件
                self.model = tf.keras.models.load_model(str(self.model_path))
                logger.info("TensorFlow H5模型加载成功")
            
            # 获取模型信息
            if hasattr(self.model, 'input_shape'):
                self.input_shape = self.model.input_shape[0]
            else:
                self.input_shape = (1, 224, 224, 3)  # 默认输入形状
            
            if hasattr(self.model, 'output_shape'):
                self.feature_dim = self.model.output_shape[-1]
            else:
                self.feature_dim = 1280  # MobileNetV3默认特征维度
            
            logger.info(f"TensorFlow模型加载成功: {self.model_path}")
            logger.info(f"输入形状: {self.input_shape}, 特征维度: {self.feature_dim}")
            return True
            
        except ImportError:
            logger.warning("tensorflow未安装，尝试回退到onnxruntime")
            return False
        except Exception as e:
            logger.error(f"加载TensorFlow模型失败: {e}")
            return False
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """预处理图像"""
        target_size = (self.input_shape[1], self.input_shape[2])
        resized = cv2.resize(image, target_size)
        
        # 归一化到[0,1]
        normalized = resized.astype(np.float32) / 255.0
        
        # 添加batch维度
        if len(normalized.shape) == 3:
            normalized = np.expand_dims(normalized, axis=0)
        
        return normalized
    
    def extract_features(self, images: List[np.ndarray]) -> np.ndarray:
        """提取特征向量"""
        if self.model is None:
            raise RuntimeError("模型未加载")
        
        features = []
        batch_size = 32  # 批处理大小
        
        for i in range(0, len(images), batch_size):
            batch_images = images[i:i+batch_size]
            batch_inputs = []
            
            for image in batch_images:
                input_data = self.preprocess_image(image)
                batch_inputs.append(input_data)
            
            batch_inputs = np.vstack(batch_inputs)
            
            # 推理
            if hasattr(self.model, 'predict'):
                batch_outputs = self.model.predict(batch_inputs, verbose=0)
            else:
                batch_outputs = self.model(batch_inputs)
            
            # L2归一化
            for output in batch_outputs:
                # 转换为numpy数组
                if hasattr(output, 'numpy'):
                    output = output.numpy()
                
                feature = output.flatten()
                feature = feature / (np.linalg.norm(feature) + 1e-8)
                features.append(feature)
        
        return np.array(features)

class ONNXExtractor(EmbeddingExtractor):
    """ONNX Runtime模型特征提取器（最终回退方案）"""
    
    def __init__(self, model_path: Union[str, Path]):
        super().__init__(model_path)
        self.session = None
    
    def load_model(self) -> bool:
        """加载ONNX模型"""
        try:
            import onnxruntime as ort
            
            if not self.model_path.exists():
                logger.error(f"ONNX模型文件不存在: {self.model_path}")
                return False
            
            # 创建推理会话
            self.session = ort.InferenceSession(str(self.model_path))
            
            # 获取输入输出信息
            input_info = self.session.get_inputs()[0]
            output_info = self.session.get_outputs()[0]
            
            self.input_shape = input_info.shape
            self.feature_dim = output_info.shape[-1]
            
            logger.info(f"ONNX模型加载成功: {self.model_path}")
            logger.info(f"输入形状: {self.input_shape}, 特征维度: {self.feature_dim}")
            return True
            
        except ImportError:
            logger.error("onnxruntime未安装，无法加载模型")
            return False
        except Exception as e:
            logger.error(f"加载ONNX模型失败: {e}")
            return False
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """预处理图像"""
        target_size = (self.input_shape[2], self.input_shape[3])
        resized = cv2.resize(image, target_size)
        
        # 归一化到[0,1]
        normalized = resized.astype(np.float32) / 255.0
        
        # 转换为NCHW格式
        if len(normalized.shape) == 3:
            normalized = np.transpose(normalized, (2, 0, 1))
            normalized = np.expand_dims(normalized, axis=0)
        
        return normalized
    
    def extract_features(self, images: List[np.ndarray]) -> np.ndarray:
        """提取特征向量"""
        if self.session is None:
            raise RuntimeError("模型未加载")
        
        features = []
        
        for image in images:
            input_data = self.preprocess_image(image)
            
            # 推理
            input_name = self.session.get_inputs()[0].name
            output_name = self.session.get_outputs()[0].name
            
            output = self.session.run([output_name], {input_name: input_data})
            output_data = output[0]
            
            # L2归一化
            feature = output_data.flatten()
            feature = feature / (np.linalg.norm(feature) + 1e-8)
            features.append(feature)
        
        return np.array(features)

def create_embedding_extractor(model_path: Union[str, Path]) -> Optional[EmbeddingExtractor]:
    """创建嵌入向量提取器，自动选择可用的后端"""
    
    # 尝试TFLite
    extractor = TFLiteExtractor(model_path)
    if extractor.load_model():
        return extractor
    
    # 尝试TensorFlow
    extractor = TensorFlowExtractor(model_path)
    if extractor.load_model():
        return extractor
    
    # 尝试ONNX
    extractor = ONNXExtractor(model_path)
    if extractor.load_model():
        return extractor
    
    logger.error("所有后端都无法加载模型")
    return None

def cosine_similarity(features1: np.ndarray, features2: np.ndarray) -> float:
    """计算余弦相似度"""
    return np.dot(features1, features2) / (np.linalg.norm(features1) * np.linalg.norm(features2))

# 导入cv2
import cv2
