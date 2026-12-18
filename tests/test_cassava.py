import os
import datetime

import pytest
import numpy as np

import cassava

base = os.path.dirname(__file__)

def test_version():
    assert cassava.__version__ == '0.5.1'

def dt_strs_to_dts(ds, fmt='%Y-%m-%dT%H:%M:%S'):
    return [datetime.datetime.strptime(d, fmt) for d in ds]

@pytest.fixture
def init_cassava():
    def _init_cassava(opts):
        conf = cassava.Cassava.DEFAULTS.copy()
        conf.update(opts)
        f = cassava.Cassava(conf=conf)

        return f

    return _init_cassava

@pytest.fixture
def dummy_rows(ncolumns=10, nrows=10):
    rows = []

    header_row = [f'v{i}' for i in range(ncolumns)]
    rows.append(header_row)

    for j in range(nrows):
        row = [j * ncolumns + i for i in range(ncolumns)]
        rows.append(row)

    return rows
 
@pytest.fixture
def dummy_cassava(init_cassava, dummy_rows):
    opts = {
        'header_row': 0,
        'first_data_row': 1
    }
    f = init_cassava(opts)
    f.rows = dummy_rows
    f.store_header()

    return f
  
@pytest.fixture
def dummy_unconfigured_cassava(init_cassava, dummy_rows):
    opts = {}
    f = init_cassava(opts)
    f.rows = dummy_rows
    f.store_header()

    return f
 
@pytest.fixture
def cells_missing_cassava():
    in_file = base + '/data/cells-missing.csv'
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1,2,3,4],
        'x_as_datetime': True
    }
    conf = cassava.Cassava.DEFAULTS.copy()
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()

        yield f

@pytest.fixture
def missing_values_cassava():
    in_file = base + '/data/missing-values.csv'
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1],
        'x_as_datetime': True
    }
    conf = cassava.Cassava.DEFAULTS.copy()
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()

        yield f

def test_store_header_ok(dummy_cassava):
    f = dummy_cassava
    assert f.header_row == ['v0','v1','v2','v3','v4','v5','v6','v7','v8','v9']

def test_store_header_skips_unconfigured_header_row_ok(dummy_unconfigured_cassava):
    f = dummy_unconfigured_cassava
    assert f.header_row == []

def test_get_column_labels_from_header_ok(dummy_cassava):
    f = dummy_cassava
    labels = f.get_column_labels_from_header([0,2])
    assert labels == ['v0','v2']

def test_get_column_labels_from_header_skips_unconfigured_header_row_ok(dummy_unconfigured_cassava):
    f = dummy_unconfigured_cassava
    labels = f.get_column_labels_from_header([0,2])
    assert labels == []

def test_get_column_data_ok(dummy_cassava):
    f = dummy_cassava
    data = f.get_column_data(0)
    assert data == [0,10,20,30,40,50,60,70,80,90]

def test_get_column_data_first_data_row_beyond_data(dummy_cassava):
    f = dummy_cassava
    f.conf['first_data_row'] = 11
    data = f.get_column_data(0)
    assert data == []

def test_get_column_data_invalid_column(dummy_cassava):
    f = dummy_cassava

    with pytest.raises(IndexError):
        data = f.get_column_data(11)

def test_get_column_data_invalid_column_forgive_mode(dummy_cassava):
    """
    In 'forgive' mode, invalid data (those that throw an exception) are
    replaced with `exc_value` (default is NaN).  In the case where an invalid
    column index is given, this will result in a list consisting solely of NaNs
    """

    f = dummy_cassava
    f.conf['forgive'] = True
    data = f.get_column_data(11)
    assert data == [np.nan,np.nan,np.nan,np.nan,np.nan,np.nan,np.nan,np.nan,np.nan,np.nan]

def test_get_column_data_column_invalid_column_forgive_mode_custom_exc_value(dummy_cassava):
    f = dummy_cassava
    f.conf['forgive'] = True
    data = f.get_column_data(11, exc_value=-999)
    assert data == [-999,-999,-999,-999,-999,-999,-999,-999,-999,-999]

@pytest.mark.parametrize(['col','missing_value','expected'], [
(1, '-999', [0,-1,-9999,np.nan,-4,np.nan,-99,-9999,-999.99,-9]),
(1, -999, [0,-1,-9999,np.nan,-4,np.nan,-99,-9999,-999.99,-9]),
(1, '-9999', [0,-1,np.nan,-999,-4,-999,-99,np.nan,-999.99,-9]),
(1, -9999, [0,-1,np.nan,-999,-4,-999,-99,np.nan,-999.99,-9]),
(1, '0', [np.nan,-1,-9999,-999,-4,-999,-99,-9999,-999.99,-9]),
(1, 0, [np.nan,-1,-9999,-999,-4,-999,-99,-9999,-999.99,-9]),
(1, '-99999', [0,-1,-9999,-999,-4,-999,-99,-9999,-999.99,-9]),
(1, -99999, [0,-1,-9999,-999,-4,-999,-99,-9999,-999.99,-9]),
(1, '-999.99', [0,-1,-9999,-999,-4,-999,-99,-9999,np.nan,-9]),
(1, -999.99, [0,-1,-9999,-999,-4,-999,-99,-9999,np.nan,-9])
])
def test_get_column_data_with_missing_value(missing_values_cassava, col, missing_value, expected):
    f = missing_values_cassava
    data = f.get_column_data(col, missing_value, func=f.to_float_with_missing_value)
    assert data == expected

@pytest.mark.parametrize(['col','missing_value','values','expected'], [
(0, 'NaN', [[0],[-1],['NaN'],[-999],[-4]], [0,-1,np.nan,-999,-4]),
(0, 'None', [[0],[-1],['None'],[-999],[-4]], [0,-1,np.nan,-999,-4]),
(0, 'null', [[0],[-1],['null'],[-999],[-4]], [0,-1,np.nan,-999,-4]),
])
def test_get_column_data_with_non_numeric_missing_value(init_cassava, col, missing_value, values, expected):
    # NaN is an odd case.  If it is present in the data, but not specified as
    # the missing_value, then float() will parse it as (math) nan.  Note that
    # this is distinct to np.nan, and can't be tested by equality, i.e. 
    # float('NaN') != float('NaN')
    opts = {
        'header_row': 0,
        'first_data_row': 1
    }
    rows = [['v0'], *values]
    f = init_cassava(opts)
    f.rows = rows
    f.store_header()
    data = f.get_column_data(col, missing_value, func=f.to_float_with_missing_value)
    assert data == expected

def test_get_column_data_datetime_ok():
    in_file = base + '/data/dt-valid.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1],
        'x_as_datetime': True
    }
    conf.update(opts)
    dts = ['1999-12-31T23:50:00','1999-12-31T23:51:00','1999-12-31T23:52:00','1999-12-31T23:53:00','1999-12-31T23:54:00','1999-12-31T23:55:00','1999-12-31T23:56:00','1999-12-31T23:57:00','1999-12-31T23:58:00','1999-12-31T23:59:00']
    expected = dt_strs_to_dts(dts, fmt='%Y-%m-%dT%H:%M:%S')

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()

        # This is the underlying function of get_x_axis_data()
        x = f.get_column_data(f.conf['xcol'], f.conf['datetime_format'], func=datetime.datetime.strptime)
        assert x == expected

def test_get_x_axis_data_with_missing_value(init_cassava):
    # Probably unusual to have x-column with missing values, but doesn't hurt
    # to test
    values = [[0,0],[-999,-1],[2,-2],[3,-999],[4,-4]]
    expected = [0,np.nan,2,3,4]
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1],
        'x_as_datetime': False,
        'missing_value': '-999'
    }
    rows = [['x','y'], *values]
    f = init_cassava(opts)
    f.rows = rows
    f.store_header()
    x = f.get_x_axis_data()
    assert x == expected

def test_get_y_axis_data_with_missing_value(init_cassava):
    values = [[0,0],[1,-1],[2,-2],[3,-999],[4,-4]]
    expected = [0,-1,-2,np.nan,-4]
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1],
        'x_as_datetime': False,
        'missing_value': '-999'
    }
    rows = [['x','y'], *values]
    f = init_cassava(opts)
    f.rows = rows
    f.store_header()
    y = f.get_y_axis_data(f.conf['ycol'][0])
    assert y == expected

def test_get_x_axis_data_datetime_ok():
    in_file = base + '/data/dt-valid.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1],
        'x_as_datetime': True
    }
    conf.update(opts)
    dts = ['1999-12-31T23:50:00','1999-12-31T23:51:00','1999-12-31T23:52:00','1999-12-31T23:53:00','1999-12-31T23:54:00','1999-12-31T23:55:00','1999-12-31T23:56:00','1999-12-31T23:57:00','1999-12-31T23:58:00','1999-12-31T23:59:00']
    expected = dt_strs_to_dts(dts, fmt='%Y-%m-%dT%H:%M:%S')

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        x = f.get_x_axis_data()
        assert x == expected

def test_get_x_axis_data_invalid_date():
    in_file = base + '/data/dt-invalid-date.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1],
        'x_as_datetime': True
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()

        with pytest.raises(ValueError):
            x = f.get_x_axis_data()

def test_get_x_axis_data_invalid_time():
    in_file = base + '/data/dt-invalid-time.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1],
        'x_as_datetime': True
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()

        with pytest.raises(ValueError):
            x = f.get_x_axis_data()

def test_get_x_axis_data_missing_datetime():
    in_file = base + '/data/dt-missing.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1],
        'x_as_datetime': True
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()

        with pytest.raises(ValueError):
            x = f.get_x_axis_data()

def test_get_x_axis_data_different_datetime_format():
    in_file = base + '/data/dt-different-format.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0,
        'ycol': [1],
        'x_as_datetime': True
    }
    conf.update(opts)

    # The datetime is in a different format to the default.  Ensure this is
    # caught, and then change the format and try again
    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()

        with pytest.raises(ValueError):
            x = f.get_x_axis_data()

        f.conf['datetime_format'] = '%d/%m/%Y %H:%M:%S'
        x = f.get_x_axis_data()

def test_compute_stats(dummy_cassava):
    f = dummy_cassava
    f.conf['ycol'] = [0]
    y = f.get_y_axis_data(f.conf['ycol'][0])
    stats = f.compute_stats(y)

def test_compute_stats_copes_with_some_nans(dummy_cassava):
    f = dummy_cassava
    f.conf['ycol'] = [0]
    f.conf['forgive'] = True
    y = f.get_y_axis_data(f.conf['ycol'][0])

    # Some NaNs in the data should be handled OK, with the stats being
    # computed on the remaining data
    y[2] = np.nan
    stats = f.compute_stats(y)

def test_compute_stats_copes_with_wholly_nans(dummy_cassava):
    f = dummy_cassava
    f.conf['ycol'] = [11]
    f.conf['forgive'] = True
    y = f.get_y_axis_data(f.conf['ycol'][0])

    # If the data are solely NaNs, then a warning is emitted
    with pytest.warns(RuntimeWarning):
        stats = f.compute_stats(y)

def test_compute_multi_plot_layout():
    conf = cassava.Cassava.DEFAULTS.copy()
    f = cassava.Cassava(conf=conf)

    # Default ncols=2, so this will push the last column onto the next row
    f.conf['ycol'] = [2,3,4]
    layout = f.compute_multi_plot_layout()
    assert layout == (2,2)

    # All columns will fit on a single row
    f.conf['ycol'] = [2,3,4]
    layout = f.compute_multi_plot_layout(ncols=3)
    assert layout == (1,3)

    # ncols > actual column count, so will be overridden to 2
    f.conf['ycol'] = [2,3]
    layout = f.compute_multi_plot_layout(ncols=3)
    assert layout == (1,2)

def test_check_column_counts(dummy_cassava):
    f = dummy_cassava
    f.conf['ycol'] = [0]
    f.conf['forgive'] = True
    f.rows[2] = [1,2,3]                # Make the second data row short
    msgs = [msg for msg in f.check_column_counts()]

    expected  = {'x': None, 'y': 1, 'data': {'is_first_row': True, 'ncols': 10}, 'status': cassava.CassavaStatus.ok}
    assert msgs[0] == expected

    expected  = {'x': None, 'y': 2, 'data': {'is_first_row': False, 'ncols': 3}, 'status': cassava.CassavaStatus.error}
    assert msgs[1] == expected

def test_check_empty_columns(cells_missing_cassava):
    f = cells_missing_cassava
    msgs = [msg for msg in f.check_empty_columns()]

    for x in range(5, 8):
        expected = {'x': x, 'y': None, 'data': {'is_empty': True}, 'status': cassava.CassavaStatus.error}
        assert msgs[x] == expected

def test_check_empty_rows(cells_missing_cassava):
    f = cells_missing_cassava
    msgs = [msg for msg in f.check_empty_rows()]

    for y in range(11, 16):
        expected = {'x': None, 'y': y, 'data': {'is_empty': True}, 'status': cassava.CassavaStatus.error}
        assert msgs[y] == expected

def test_check_column_outliers_iqr(dummy_cassava):
    f = dummy_cassava
    f.conf['ycol'] = [1]
    f.rows[2][1] = 1000                # Make cell 1,2 an outlier
    msgs = [msg for msg in f.check_column_outliers_iqr()]

    expected = {'x': 1, 'y': 2, 'data': {'value': 1000}, 'status': cassava.CassavaStatus.error}
    assert msgs[0] == expected

def test_read_utf8_encoded_file_implicitly():
    in_file = base + '/data/encoded_utf-8.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'ycol': [1,2]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()

def test_read_utf8_encoded_file_explicitly():
    in_file = base + '/data/encoded_utf-8.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'ycol': [1,2]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, encoding='utf-8', conf=conf) as f:
        f.read()

def test_read_non_utf8_encoded_file_implicitly():
    in_file = base + '/data/encoded_iso-8859-15.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'ycol': [1,2]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        with pytest.raises(UnicodeDecodeError):
            f.read()

def test_read_non_utf8_encoded_file_explicitly():
    in_file = base + '/data/encoded_iso-8859-15.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'ycol': [1,2]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, encoding='utf-8', conf=conf) as f:
        with pytest.raises(UnicodeDecodeError):
            f.read()

def test_read_non_utf8_encoded_file_with_correct_encoding():
    in_file = base + '/data/encoded_iso-8859-15.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'ycol': [1,2]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, encoding='ISO-8859-15', conf=conf) as f:
        f.read()

def test_read_non_utf8_encoded_file_with_compatible_encoding():
    in_file = base + '/data/encoded_iso-8859-15.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'ycol': [1,2]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, encoding='Windows-1252', conf=conf) as f:
        f.read()

def test_comment_character_overrides_defaults():
    in_file = base + '/data/xcsv.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'comment': '#',
        'xcol': 0,
        'ycol': [1]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        assert f.conf['header_row'] == 4
        assert f.conf['first_data_row'] == 5
        assert f.header_row == ['id','count']
        assert f.rows[f.conf['first_data_row']] == ['0','70']

def test_comment_character_overrides_opts():
    in_file = base + '/data/xcsv.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'comment': '#',
        'xcol': 0,
        'ycol': [1]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        assert f.conf['header_row'] == 4
        assert f.conf['first_data_row'] == 5
        assert f.header_row == ['id','count']
        assert f.rows[f.conf['first_data_row']] == ['0','70']

def test_comment_character_not_present_does_not_override_defaults():
    in_file = base + '/data/dt-valid.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'comment': '#',
        'xcol': 0,
        'ycol': [1]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        assert f.conf['header_row'] == cassava.Cassava.DEFAULTS['header_row']
        assert f.conf['first_data_row'] == cassava.Cassava.DEFAULTS['first_data_row']
        assert f.header_row == []
        assert f.rows[f.conf['first_data_row']] == ['Datetime','Temperature']

def test_comment_character_not_present_does_not_override_opts():
    in_file = base + '/data/dt-valid.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 2,
        'first_data_row': 3,
        'comment': '#',
        'xcol': 0,
        'ycol': [1]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        assert f.conf['header_row'] == 2
        assert f.conf['first_data_row'] == 3
        assert f.header_row == ['1999-12-31T23:51:00','-1']
        assert f.rows[f.conf['first_data_row']] == ['1999-12-31T23:52:00','-2']

def test_comment_character_different_does_not_override_defaults():
    in_file = base + '/data/xcsv.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'comment': '/',
        'xcol': 0,
        'ycol': [1]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        assert f.conf['header_row'] == cassava.Cassava.DEFAULTS['header_row']
        assert f.conf['first_data_row'] == cassava.Cassava.DEFAULTS['first_data_row']
        assert f.header_row == []
        assert f.rows[f.conf['first_data_row']] == ['# id: 1']

def test_comment_character_different_does_not_override_opts():
    in_file = base + '/data/xcsv.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'comment': '/',
        'xcol': 0,
        'ycol': [1]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        assert f.conf['header_row'] == 0
        assert f.conf['first_data_row'] == 1
        assert f.header_row == ['# id: 1']
        assert f.rows[f.conf['first_data_row']] == ['# title: The title']

def test_comment_character_not_start_of_line_fails():
    in_file = base + '/data/xcsv.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'comment': ':',
        'xcol': 0,
        'ycol': [1]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        assert f.conf['header_row'] == 0
        assert f.conf['first_data_row'] == 1
        assert f.header_row == ['# id: 1']
        assert f.rows[f.conf['first_data_row']] == ['# title: The title']

@pytest.mark.parametrize(['path','opts','expected'], [
('/data/dt-valid.csv', {'comment': '#'}, {'header_row': None, 'first_data_row': 0, 'has_commented_header': False}),
('/data/xcsv.csv', {'comment': '#'}, {'header_row': 4, 'first_data_row': 5, 'has_commented_header': True}),
('/data/encoded_utf-8_xcsv_bom.csv', {'comment': '#'}, {'header_row': 2, 'first_data_row': 3, 'has_commented_header': True})
])
def test_process_commented_header(path, opts, expected):
    in_file = base + path
    conf = cassava.Cassava.DEFAULTS.copy()
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        has_commented_header = f.process_commented_header()
        assert has_commented_header == expected['has_commented_header']
        assert f.conf['header_row'] == expected['header_row']
        assert f.conf['first_data_row'] == expected['first_data_row']

@pytest.mark.parametrize(['path','opts','expected'], [
('/data/dt-valid.csv', {'header_row': 0, 'first_data_row': 1}, {'x': 0, 'y': 0, 'data': {'has_bom': False}, 'status': cassava.CassavaStatus.ok}),
('/data/encoded_utf-8.csv', {'header_row': 0, 'first_data_row': 1}, {'x': 0, 'y': 0, 'data': {'has_bom': False}, 'status': cassava.CassavaStatus.ok}),
('/data/encoded_utf-8_bom.csv', {'header_row': 0, 'first_data_row': 1}, {'x': 0, 'y': 0, 'data': {'has_bom': True}, 'status': cassava.CassavaStatus.warn}),
('/data/xcsv.csv', {'comment': '#'}, {'x': 0, 'y': 0, 'data': {'has_bom': False}, 'status': cassava.CassavaStatus.ok}),
('/data/encoded_utf-8_xcsv.csv', {'comment': '#'}, {'x': 0, 'y': 0, 'data': {'has_bom': False}, 'status': cassava.CassavaStatus.ok}),
('/data/encoded_utf-8_xcsv_bom.csv', {'comment': '#'}, {'x': 0, 'y': 0, 'data': {'has_bom': True}, 'status': cassava.CassavaStatus.warn})
])
def test_check_bom(path, opts, expected):
    in_file = base + path
    conf = cassava.Cassava.DEFAULTS.copy()
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        msg = f.check_bom()
        assert msg == expected

# Be careful with expected output - the stats lines have some trailing space
@pytest.mark.parametrize(['fmt','expected'], [
('.2g',
"""Column stats:
    column min    mean     max q1     median   q3   std     
    1      -1e+04 -2.3e+03 0   -1e+03 -5.5e+02 -5.2 3.9e+03 
Column outliers (1.5 * IQR):
    column,row value  
    1,3        -1e+04 
    1,8        -1e+04 
"""),
('.4g',
"""Column stats:
    column min   mean  max q1     median q3    std  
    1      -9999 -2311 0   -999.7 -549   -5.25 3867 
Column outliers (1.5 * IQR):
    column,row value 
    1,3        -9999 
    1,8        -9999 
"""),
('.6g',
"""Column stats:
    column min   mean    max q1       median q3    std     
    1      -9999 -2310.9 0   -999.743 -549   -5.25 3867.34 
Column outliers (1.5 * IQR):
    column,row value 
    1,3        -9999 
    1,8        -9999 
"""),
('.8g',
"""Column stats:
    column min   mean      max q1        median q3    std      
    1      -9999 -2310.899 0   -999.7425 -549   -5.25 3867.342 
Column outliers (1.5 * IQR):
    column,row value 
    1,3        -9999 
    1,8        -9999 
"""),
('.2f',
"""Column stats:
    column min      mean     max  q1      median  q3    std     
    1      -9999.00 -2310.90 0.00 -999.74 -549.00 -5.25 3867.34 
Column outliers (1.5 * IQR):
    column,row value    
    1,3        -9999.00 
    1,8        -9999.00 
"""),
('.4f',
"""Column stats:
    column min        mean       max    q1        median    q3      std       
    1      -9999.0000 -2310.8990 0.0000 -999.7425 -549.0000 -5.2500 3867.3420 
Column outliers (1.5 * IQR):
    column,row value      
    1,3        -9999.0000 
    1,8        -9999.0000 
"""),
])
def test_print_stats_float_format_specifier(capsys, fmt, expected):
    in_file = base + '/data/missing-values.csv'
    conf = cassava.Cassava.DEFAULTS.copy()
    opts = {
        'header_row': 0,
        'first_data_row': 1,
        'xcol': 0, 'ycol': [1]
    }
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        f.print_stats(fmt=fmt)
        captured = capsys.readouterr()
        assert captured.out == expected

@pytest.mark.parametrize(['statuses','expected'], [
([cassava.CassavaStatus.undefined], cassava.CassavaStatus.undefined),
([cassava.CassavaStatus.neutral], cassava.CassavaStatus.neutral),
([cassava.CassavaStatus.ok], cassava.CassavaStatus.ok),
([cassava.CassavaStatus.ok, cassava.CassavaStatus.warn], cassava.CassavaStatus.warn),
([cassava.CassavaStatus.ok, cassava.CassavaStatus.warn, cassava.CassavaStatus.error], cassava.CassavaStatus.error),
([cassava.CassavaStatus.error, cassava.CassavaStatus.warn, cassava.CassavaStatus.ok], cassava.CassavaStatus.error),
([cassava.CassavaStatus.error, cassava.CassavaStatus.ok, cassava.CassavaStatus.warn], cassava.CassavaStatus.error),
([cassava.CassavaStatus.warn, cassava.CassavaStatus.ok, cassava.CassavaStatus.error], cassava.CassavaStatus.error),
])
def test_set_overall_status(dummy_cassava, statuses, expected):
    f = dummy_cassava

    for status in statuses:
        f.set_overall_status(status)
    assert f.status == expected

def test_set_overall_status_invalid_type(dummy_cassava):
    f = dummy_cassava

    with pytest.raises(TypeError):
        f.set_overall_status(1)

@pytest.mark.parametrize(['path','opts','expected'], [
('/data/dt-valid.csv', {'header_row': 0, 'first_data_row': 1}, cassava.CassavaStatus.ok),
('/data/encoded_utf-8_bom.csv', {'header_row': 0, 'first_data_row': 1}, cassava.CassavaStatus.warn),
('/data/cells-missing.csv', {'header_row': 0, 'first_data_row': 1}, cassava.CassavaStatus.error),
])
def test_set_overall_status_from_test_data(path, opts, expected):
    in_file = base + path
    conf = cassava.Cassava.DEFAULTS.copy()
    conf.update(opts)

    with cassava.Cassava(path=in_file, conf=conf) as f:
        f.read()
        f.print_qc()
        assert f.status == expected

