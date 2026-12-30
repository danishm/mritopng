"""Tests for mritopng"""

import io
import os
import sys
import uuid
import shutil
import tempfile
import unittest
import png
import pydicom
import mritopng
import traceback
import numpy as np
from mritopng import contrast


test_out_path = os.path.abspath(os.path.join(os.path.dirname( __file__ ), '..', 'build', 'test'))
shutil.rmtree(test_out_path, ignore_errors=True)
os.makedirs(test_out_path)


def read_shades(png_path):
    """ Reads the shades of a grayscale PNG file into a 2D array """
    with open(png_path, 'rb') as png_file:
        _, _, rows, _ = png.Reader(file=png_file).read()
        return np.vstack([np.array(row) for row in rows])


def same_picture(path_a, path_b):
    """ Compares the shades and not the bytes of the files, because
        each version of pypng compresses the same picture differently
    """
    return np.array_equal(read_shades(path_a), read_shades(path_b))


def make_scan(pixels):
    """ Makes a DICOM file in memory with the given pixels """
    pixels = np.asarray(pixels, np.uint16)
    curr_path = os.path.dirname(os.path.realpath(__file__))
    scan = pydicom.dcmread(os.path.join(curr_path, 'data', 'no-black.dcm'))
    scan.Rows, scan.Columns = pixels.shape
    scan.PixelData = pixels.tobytes()

    mri_file = io.BytesIO()
    scan.save_as(mri_file)
    mri_file.seek(0)
    return mri_file


class TestMRIToPNG(unittest.TestCase):
    """ Basic tests for mritopng """

    def test_no_syntax_errors(self):
        """ Test whether mritopng library got built """
        if 'mri_to_png' not in dir(mritopng):
            self.fail()

    def test_convert_file(self):
        """ Tests conversion of a single DICOM file """
        curr_path = os.path.dirname(os.path.realpath(__file__))
        sample_path = os.path.join(curr_path, 'data', 'samples', 'dicom1')
        expected_path = os.path.join(curr_path, 'data', 'expected', 'dicom1.png')
        actual_path = os.path.join(test_out_path, 'dicom1.png')

        print('Actual File Path: %s' % actual_path)

        # Try the file conversion
        try:
            mritopng.convert_file(sample_path, actual_path)
        except Exception as err:
            self.fail('%s' % err)

        self.assertTrue(same_picture(actual_path, expected_path),
                        'PNG generated from dicom1 does not match the expected version')
    

    def test_convert_file_with_negative_values(self):
        """ Tests DICOM files with negative values, which are clipped to 0 """

        cases = ['000012.dcm', '000017.dcm']
        curr_path = os.path.dirname(os.path.realpath(__file__))

        for case in cases:
            
            sample_path = os.path.join(curr_path, 'data', 'samples', case)
            expected_path = os.path.join(curr_path, 'data', 'expected', case + '.png')
            actual_path = os.path.join(test_out_path, case + '.png')

            print('Actual File Path: %s' % actual_path)

            # Try the file conversion
            try:
                mritopng.convert_file(sample_path, actual_path)
            except Exception as err:
                self.fail('%s' % err)
            
            self.assertTrue(same_picture(actual_path, expected_path),
                            'PNG generated from dicom1 does not match the expected version')
    
    def test_convert_file_auto_contrast(self):
        cases = ['dicom1', '000012.dcm', '000017.dcm']
        curr_path = os.path.dirname(os.path.realpath(__file__))
        os.makedirs(os.path.join(test_out_path, 'auto-contrast'))

        for case in cases:
            
            sample_path = os.path.join(curr_path, 'data', 'samples', case)
            expected_path = os.path.join(curr_path, 'data', 'expected', 'auto-contrast', case + '.png')
            actual_path = os.path.join(test_out_path, 'auto-contrast', case + '.png')

            print('Actual File Path: %s' % actual_path)

            # Try the file conversion
            try:
                print('>>> Here')
                mritopng.convert_file(sample_path, actual_path, auto_contrast=True)
                print('<<<')
            except Exception as err:
                traceback.print_exc(file=sys.stdout)
                self.fail('%s' % err)

            self.assertTrue(same_picture(actual_path, expected_path),
                            'PNG generated from dicom1 does not match the expected version')

    
    def test_contrast_histogram(self):
        curr_path = os.path.dirname(os.path.realpath(__file__))
        sample_path = os.path.join(curr_path, 'data', 'samples', '000017.dcm')
        image = mritopng.extract_grayscale_image(sample_path)
        histogram, _ = np.histogram(image.image.ravel(), np.arange(0,256))

        for bin, shade in enumerate(histogram):
            print('%d\t%d' % (shade, histogram[bin]))
        
        a = contrast.shade_at_percentile(histogram, 0.05)
        b = contrast.shade_at_percentile(histogram, 0.95)
        print("a = %d" % a)
        print("b = %d" % b)
        # raise Exception("test failed")
    
    def test_auto_contrast(self):
        image_2d = np.array([
            [0, 0, 5, 5],
            [5, 5, 5, 5],
            [5, 10, 10, 5],
            [5, 5, 5, 1]
        ])

        image = mritopng.GrayscaleImage(image_2d, 4, 4)

        result = contrast.auto_contrast(image)

        expected = np.array([
            [0, 0, 127, 127],
            [127, 127, 127, 127],
            [127, 255, 255, 127],
            [127, 127, 127, 25]
        ])

        if not np.array_equal(result.image, expected):
            raise Exception("Expected:\n%s\n\nActual:\n%s\n"%(expected, result.image))

    def test_auto_contrast_without_black(self):
        """ The darkest shade should become black and the lightest white,
            even when the image has no black in it to begin with
        """
        image = mritopng.GrayscaleImage(np.array([[50, 50], [150, 250]]), 2, 2)

        result = contrast.auto_contrast(image)

        # (150 - 50) * 255 / (250 - 50) = 127.5, which is stored as 127
        np.testing.assert_array_equal(result.image, [[0, 0], [127, 255]])

    def test_convert_file_auto_contrast_without_black(self):
        """ Same as above, starting from a DICOM file. no-black.dcm is made up,
            with three bands that have the values 1000, 2500 and 4000
        """
        curr_path = os.path.dirname(os.path.realpath(__file__))
        sample_path = os.path.join(curr_path, 'data', 'no-black.dcm')
        actual_path = os.path.join(test_out_path, 'no-black.png')

        mritopng.convert_file(sample_path, actual_path, auto_contrast=True)

        shades = read_shades(actual_path)
        self.assertEqual((12, 12), shades.shape)
        self.assertEqual([0, 128, 255], [int(shades[row, 0]) for row in (0, 4, 8)])

    def test_black_scan(self):
        """ A completely black scan should become a black picture """
        for do_auto_contrast in (False, True):
            with self.subTest(auto_contrast=do_auto_contrast):
                png_file = io.BytesIO()

                # Dividing by zero is only a warning in numpy
                with np.errstate(all='raise'):
                    mritopng.mri_to_png(make_scan(np.zeros((4, 6))), png_file, do_auto_contrast)

                width, height, rows, _ = png.Reader(bytes=png_file.getvalue()).read()
                self.assertEqual((6, 4), (width, height))
                self.assertEqual({0}, {shade for row in rows for shade in row})

    def test_auto_contrast_keeps_small_details(self):
        """ When almost all of the image has the same shade, the few pixels
            that differ should not disappear
        """
        pixels = np.zeros((20, 20), np.uint8)
        pixels[5, 5:8] = [100, 200, 255]
        image = mritopng.GrayscaleImage(pixels, 20, 20)

        with np.errstate(all='raise'):
            result = contrast.auto_contrast(image)

        np.testing.assert_array_equal(result.image, pixels)

    def test_auto_contrast_single_shade(self):
        """ There is no contrast to improve in an image with a single shade """
        for shade in (0, 100, 255):
            with self.subTest(shade=shade):
                pixels = np.full((4, 4), shade, np.uint8)
                image = mritopng.GrayscaleImage(pixels, 4, 4)

                with np.errstate(all='raise'):
                    result = contrast.auto_contrast(image)

                np.testing.assert_array_equal(result.image, pixels)

    def test_folder_convert(self):
        curr_path = os.path.dirname(os.path.realpath(__file__))
        mri_dir_path = os.path.join(curr_path, 'data', 'samples')
        temp_path = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, temp_path)
        png_dir_path = os.path.join(temp_path, 'png_dir')

        mritopng.convert_folder(mri_dir_path, png_dir_path)
        
        valid_files = {'dicom1.png', '000012.dcm.png', '000017.dcm.png'}
        converted_files = set(os.listdir(png_dir_path))

        self.assertEqual(valid_files, converted_files, 'Invalid dicom left a stray png file.')
