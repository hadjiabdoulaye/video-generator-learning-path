"""PDF to images conversion."""

from pathlib import Path
from typing import List

from PIL import Image

from ..utils.logger import get_logger

logger = get_logger(__name__)


class PDFConverter:
    """Convert PDF files to images."""
    
    def __init__(self, output_dir: Path):
        """Initialize converter.
        
        Args:
            output_dir: Directory to save converted images
        """
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def convert(self, pdf_path: Path, dpi: int = 200) -> List[Path]:
        """Convert PDF to images.
        
        Args:
            pdf_path: Path to PDF file
            dpi: Resolution for conversion
            
        Returns:
            List of paths to converted images
            
        Raises:
            FileNotFoundError: If PDF file doesn't exist
            ImportError: If PDF library is not installed
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        logger.info(f"Converting PDF: {pdf_path}")
        
        try:
            import pypdfium2 as pdfium
            
            pdf = pdfium.PdfDocument(str(pdf_path))
            images = []
            
            logger.info(f"Processing {len(pdf)} pages...")
            
            for page_number in range(len(pdf)):
                page = pdf[page_number]
                bitmap = page.render(scale=dpi / 72)
                pil_image = bitmap.to_pil()
                images.append(pil_image)
                logger.debug(f"Converted page {page_number + 1}/{len(pdf)}")
            
        except ImportError:
            try:
                from pdf2image import convert_from_path
                logger.info("Using pdf2image for conversion...")
                images = convert_from_path(str(pdf_path), dpi=dpi)
            except ImportError:
                raise ImportError(
                    "No PDF library available. Install pypdfium2 or pdf2image:\n"
                    "  uv add pypdfium2"
                )
        
        # Save images
        image_paths = []
        for i, image in enumerate(images):
            image_path = self.output_dir / f"slide-{i}.jpg"
            image.save(image_path, 'JPEG', quality=95)
            image_paths.append(image_path)
            logger.debug(f"Saved: {image_path}")
        
        logger.info(f"✓ Converted {len(image_paths)} slides")
        return image_paths