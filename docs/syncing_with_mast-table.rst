
Syncing with `mast-table`
=========================

`mast-table <https://github.com/spacetelescope/mast-table>`_ is an interactive table widget for
Jupyter notebooks for browsing query results from the 
`Mikulski Archive for Space Telescopes (MAST) <https://mast.stsci.edu/>`_. 
The `~mast_aladin.app.MastAladin` method `~mast_aladin.app.MastAladin.add_table`
can be used to add a `~mast_aladin.app.MastTable` instance, which then results in
synced filtering and selection between the two widgets. Selections and filters set
in ``mast-table`` are then synced to show in ``mast-aladin``, and selections
in ``mast-aladin`` are then synced to show in ``mast-table``.

Creating a ``mast-table``
-------------------------

`~mast_aladin.app.MastTable` instances can contain sources (defined by right ascension
and declination columns) or footprints (defined by ``s_region`` column with values of
`STC-S region <https://ivoa.net/documents/STC-S/>`_ strings describing the
observation footprint). 

We will use astroquery to retrieve an observation query result table (which contains the
``s_region`` column of footprints), and then we will initialize a
`~mast_table.mast_table.MastTable` widget with the query results. We then display the
``obs_table`` in a sidecar splitting the bottom of the screen.

.. code-block:: python

    from astroquery.mast import MastMissions
    from mast_table import MastTable

    import astropy.units as u
    from astropy.coordinates import SkyCoord    

    coord = SkyCoord(ra=9.701, dec=40.76, unit=u.deg)

    mission_search = MastMissions(mission='jwst')
    observations = mission_search.query_region(
        coordinates=coord,    # location of stellar merger
        radius=8 * u.arcmin   # cone search radius
    )

    obs_table = MastTable(observations)
    obs_table.show(
        loc="sidecar:split-bottom", # display in a sidecar
        title="jwst_obs",           # set title of sidecar
    )

Loading a ``mast-table`` into ``mast-aladin``
---------------------------------------------

First, we need to establish and display a ``mast-aladin`` instance, which we can do by running the following:

.. code-block:: python

    from mast_aladin import MastAladin

    mast_aladin = MastAladin(
        target=coord,  # center sky coordinate
        fov=0.25       # field of view [degrees]
    )
    mast_aladin.show() # default to display in a sidecar split to the right

Now, let's add our ``obs_table`` to ``mast_aladin`` using the method `~mast_aladin.app.MastAladin.add_table`.

.. code-block:: python

    obs_overlay = mast_aladin.add_table(
        obs_table,
        name='jwst_obs',
    )

The Jupyter Lab workspace should now look like this:

.. image:: https://github.com/spacetelescope/widget-docs/blob/main/mast-aladin/sync_with_mast-table/initial_layout.png?raw=true
    :width: 100%
    :align: center
    :class: outlined

|

Since our ``obs_table`` contains footprints defined in the ``s_region`` column, those footprints
are what render in ``mast_aladin``.

Synced selection and filtering
------------------------------

As mentioned above, we can now set selections and filters in ``mast-table``,
which then sync and show in ``mast-aladin``. The same applies in reverse, so selections
in ``mast-aladin`` are also synced to show in ``mast-table``. 

We can set selections using ``mast-table`` API to see this in-action. Try running the
following cell to select all rows with ``observtn == 2``. 

.. code-block:: python

    obs_table.select(
        obs_table.table["observtn"] == 2
    )

There are now 28 selected rows in ``mast-table`` and a corresponding 28 selected footprints
in ``mast-aladin`` (which are rendered in lime green upon selection).

Now, let's apply a filter in ``mast-table``. Leveraging the same workflow described
`(here) <https://mast-table.readthedocs.io/latest/catalogs.html#filters>`_, we will filter to
only see observations from ``program==12487``. With the selections set above and the filter we just
applied, the Jupyter Lab workspace should now look like this:

.. image:: https://github.com/spacetelescope/widget-docs/blob/main/mast-aladin/sync_with_mast-table/selected_and_filtered.png?raw=true
    :width: 100%
    :align: center
    :class: outlined

|

We can see our ``obs_table`` is now of length 27 with 13 selected rows, and our ``mast_aladin`` instance
also now shows 27 footprints with 13 of them selected. 
