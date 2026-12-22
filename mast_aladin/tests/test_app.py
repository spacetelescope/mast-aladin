from unittest.mock import Mock, patch
from astropy.table import Table, QTable
import pytest

from mast_table import MastTable

from mast_aladin.app import MastAladin, gca
from mast_aladin.utils.validators import guess_coord_cols


@pytest.mark.parametrize(
    ("selection_kwargs", "expected_options"),
    [
        pytest.param(
            {},
            {"selection_mode": "skewer"},
            id="default-selection-mode",
        ),
        pytest.param(
            {"selection_mode": "edge"},
            {"selection_mode": "edge"},
            id="snake-case-override",
        ),
        pytest.param(
            {"selectionMode": "edge"},
            {"selectionMode": "edge"},
            id="camel-case-override",
        ),
    ],
)
def test_selection_mode_defaults(selection_kwargs, expected_options):
    app = MastAladin(**selection_kwargs)
    selection_options = {
        key: value
        for key, value in app._init_options.items()
        if key in {"selection_mode", "selectionMode"}
    }

    assert selection_options == expected_options


def test_current_app(MastAladin_app):
    # MastAladin_app should be the current instance of the app
    assert gca() == MastAladin_app

    # create new app instance
    instance2 = MastAladin()

    # gca should refer to the newly instantiated app:
    assert gca() == instance2


@patch("mast_aladin.utils.parquet.table_from_s3")
def test_add_astropy_table(mock_table_from_s3, MastAladin_app):
    """
    Test that the add_table method functions as defined by ipyaladin when
    given an astropy table, and that parquet logic is not invoked.
    """
    table = Table(names=['ra', 'dec'], data=[[10.0], [-5.0]])

    result = MastAladin_app.add_table(table)

    mock_table_from_s3.assert_not_called()
    assert result["type"] == "table"


@patch("mast_aladin.utils.parquet.table_from_s3")
def test_add_parquet_table(mock_table_from_s3, MastAladin_app):
    """
    Test that the add_table method correctly handles parquet URIs and invokes
    the super method from ipyaladin.
    """
    mock_table = Table(names=['ra', 'dec'], data=[[10.0], [-5.0]])
    mock_table_from_s3.return_value = mock_table
    parquet_uri = "s3://some-bucket/test.parquet"

    result = MastAladin_app.add_table(
        parquet_uri,
        shape="circle",
        include_column_names=["ra", "dec"]
    )

    mock_table_from_s3.assert_called_once_with(
        parquet_uri,
        ["ra", "dec"]
    )
    assert result["type"] == "table"
    assert result['options']['shape'] == "circle"


def test_add_mast_table(MastAladin_app):
    """
    Test that the add_table method correctly handles MastTables.
    """
    stcs_string = "Circle ICRS 202.4656816 +47.1999842 0.04"
    table = Table(names=['ra', 'dec', 's_region'], data=[[10.0], [-5.0], [stcs_string]])
    mast_table = MastTable(table)
    mast_table_id = id(mast_table)
    mast_table_overlay = MastAladin_app.add_table(mast_table)

    # confim options contains the mast_table_id
    assert mast_table_overlay["options"]["mast_table_id"] == mast_table_id

    # confirm the number of listeners and that the correct keys are present
    assert list(MastAladin_app._mast_table_listeners.keys()) == [mast_table_id]
    assert list(MastAladin_app._mast_table_names.keys()) == ["catalog"]
    assert list(MastAladin_app._selected_mask_listeners.keys()) == ["catalog"]

    # update the overlay name to check cleanup
    mast_table_overlay.update(name="test")

    # confirm the number of listeners and that the correct keys are present
    assert list(MastAladin_app._mast_table_listeners.keys()) == [mast_table_id]
    assert list(MastAladin_app._mast_table_names.keys()) == ["test"]
    assert list(MastAladin_app._selected_mask_listeners.keys()) == ["test"]

    # remove the overlay to check cleanup
    MastAladin_app.remove_overlay("test")

    # confirm there are no listeners
    assert list(MastAladin_app._mast_table_listeners.keys()) == []
    assert list(MastAladin_app._mast_table_names.keys()) == []
    assert list(MastAladin_app._selected_mask_listeners.keys()) == []


@patch("mast_aladin.utils.parquet.table_from_s3")
def test_add_invalid_table(mock_table_from_s3, MastAladin_app):
    """
    Test that an invalid parquet table not from S3 raises a ValueError
    """
    mock_table = Mock()
    mock_table_from_s3.return_value = mock_table
    parquet_uri = "https://some-bucket/test.parquet"

    with pytest.raises(ValueError):
        MastAladin_app.add_table(parquet_uri)

    mock_table_from_s3.assert_not_called()


def test_guess_ra_dec_columns(MastAladin_app):
    """
    Test that the guess_coord_cols function correctly identifies RA and Dec columns
    from a given astropy table.
    """
    # these are the unique variations in VO TAP query outputs
    ra_variations = ['ALPHA_J2000', 'RA', 'RA_deg', 'matchra', 'ra', 'ra_img', 'radeg',
                     'ramean', 's_ra', 'sci_ra', 'targ_ra', 'trgposra']
    dec_variations = ['DEC', 'DEC_deg', 'DELTA_J2000', 'dec', 'decdeg', 'decl',
                      'decl_img', 'decmean', 'matchdec', 's_dec', 'sci_dec', 'targ_dec',
                      'trgposdec']

    variations_to_pass = list(zip(ra_variations, dec_variations))

    for v in variations_to_pass:
        ra, dec = v
        tab = QTable({ra: [10.0], dec: [-5.0]})

        guess_ra, guess_dec = guess_coord_cols(tab)
        assert guess_ra == ra
        assert guess_dec == dec
        MastAladin_app.add_table(tab)

    # check that certain strings that contain 'ra' and 'dec' substrings are not
    # misidentified as coordinate columns
    tab = QTable({'radial_velocity': [10.0], 'fluxradius': [5.0], 'decrement': [1.0]})
    guess_ra, guess_dec = guess_coord_cols(tab)
    # none of the column names in the input table should have been identified as RA or Dec columns,
    # so they should be set as a placeholder value of '---'
    assert guess_ra == '---'
    assert guess_dec == '---'


def test_illegal_column_names(MastAladin_app):
    tab = QTable({'ra': [10.0], 'dec': [5.0]})

    with pytest.raises(ValueError):
        MastAladin_app.add_table(tab, ra_field='nonexistent_ra', dec_field='nonexistent_dec')


def test_show_invalid_locs():
    """
    Test that the show method correctly raises errors for invalid locs.
    """
    ma = MastAladin()

    # check invalid loc type
    with pytest.raises(TypeError, match="Invalid loc type provided. Must be a string."):
        ma.show(loc=1234)

    # check invalid sidecar anchor
    with pytest.raises(ValueError, match="Invalid anchor provided. Must be one of"):
        ma.show(loc="sidecar:invalid")

    # check invalid sidecar ref
    with pytest.raises(ValueError, match="Invalid ref provided. Must be a `Sidecar`"):
        ma.show(ref="invalid_ref")
    with pytest.raises(ValueError, match="Invalid ref provided. App must have an"):
        ma.show(ref=ma)
    ma.sidecar = "fake"
    with pytest.raises(ValueError, match="Invalid ref provided. App must have an"):
        ma.show(ref=ma)

    # check invalid popout anchor
    with pytest.raises(
        ValueError,
        match="Invalid anchor provided. Must be 'window' or 'tab'"
    ):
        ma.show(loc="popout:invalid")

    # check invalid loc str
    with pytest.raises(
        ValueError,
        match="Invalid loc provided. Must be 'inline', 'sidecar', or 'popout'."
    ):
        ma.show(loc="invalid")
